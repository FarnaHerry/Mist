// SPDX-License-Identifier: MIT
#include <QtWaylandClient/private/qwaylandintegration_p.h>
#include <QtWaylandClient/private/qwaylandshmbackingstore_p.h>
#include <QtWaylandClient/private/qwaylandwindow_p.h>
#include <QtWaylandClient/private/qwaylanddisplay_p.h>
#include <QtWaylandClient/private/qwaylandshm_p.h>
#include <qpa/qplatformintegrationplugin.h>
#include <QApplication>
#include <QPainter>
#include <QPointer>
#include <QStyle>
#include <QTimer>
#include <QWidget>
#include <QWindow>
#include <fcntl.h>
#include <sys/mman.h>
#include <unistd.h>
#include <utility>

static_assert(QT_VERSION == QT_VERSION_CHECK(6, 12, 1), "Revalidate Qt Wayland private ABI");

using namespace QtWaylandClient;

namespace {
constexpr int MiB = 1024 * 1024;
// Only QWidget raster surfaces on the GUI thread enter the pool.
constexpr int processBudget = 96 * MiB;
int reserved = 0;

struct Buffer final : QWaylandBuffer {
    QSize dimensions;
    int ratio;
    QSize size() const override { return dimensions; }
    int scale() const override { return ratio; }
};

// A wl_buffer is immutable in size. Its underlying pages, however, can be
// reused for a different size once the compositor releases the old buffer.
struct Slot {
    std::unique_ptr<Buffer> buffer;
    QImage pixels;
    QRegion valid;
    wl_shm_pool *pool = nullptr;
    void *base = nullptr;
    int capacity = 0;

    ~Slot() { clear(); }
    void clear()
    {
        buffer.reset();
        pixels = {};
        valid = {};
        if (pool) wl_shm_pool_destroy(pool);
        if (capacity) {
            munmap(base, capacity);
            reserved -= capacity;
        }
        pool = nullptr;
        base = nullptr;
        capacity = 0;
    }

    bool allocate(wl_shm *shm, int cap)
    {
        if (reserved - capacity + cap > processBudget) return false;
        clear();
        const int fd = memfd_create("mist-resize", MFD_CLOEXEC | MFD_ALLOW_SEALING);
        if (fd < 0) return false;
        // Reserve the pages before exposing the mapping to QPainter.
        if (posix_fallocate(fd, 0, cap) || fcntl(fd, F_ADD_SEALS, F_SEAL_SHRINK | F_SEAL_SEAL) < 0) {
            close(fd);
            return false;
        }
        void *ptr = mmap(nullptr, cap, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
        if (ptr != MAP_FAILED) pool = wl_shm_create_pool(shm, fd, cap);
        close(fd);
        if (!pool) {
            if (ptr != MAP_FAILED) munmap(ptr, cap);
            return false;
        }
        capacity = cap;
        reserved += cap;
        base = ptr;
        return true;
    }

    bool prepare(wl_shm *shm, wl_event_queue *queue, QSize size, int ratio)
    {
        // Keep row offsets stable across small horizontal changes.
        const int stride = (size.width() * 4 + 2047) & ~2047;
        const qint64 bytes = qint64(stride) * size.height();
        if (bytes <= 0 || bytes > 24 * MiB) return false;
        if (pixels.bytesPerLine() != stride || pixels.devicePixelRatio() != ratio) valid = {};
        if (bytes > capacity && !allocate(shm, (bytes + 2*MiB-1) & ~(2*MiB-1))) return false;
        auto *buf = wl_shm_pool_create_buffer(pool, 0, size.width(), size.height(), stride,
                                             WL_SHM_FORMAT_ARGB8888);
        if (!buf) return false;
        wl_proxy_set_queue(reinterpret_cast<wl_proxy *>(buf), queue);
        buffer = std::make_unique<Buffer>();
        buffer->dimensions = size;
        buffer->ratio = ratio;
        buffer->init(buf);
        pixels = QImage(static_cast<uchar *>(base), size.width(), size.height(), stride,
                        QImage::Format_ARGB32_Premultiplied);
        pixels.setDevicePixelRatio(ratio);
        return !pixels.isNull();
    }
};

class Store final : public QWaylandShmBackingStore {
    using Default = QWaylandShmBackingStore;
    QWaylandDisplay *display;
    wl_event_queue *queue = nullptr;
    Slot ring[4];
    Slot *current = nullptr;
    QPointer<QWidget> owner;
    QTimer idle;
    QSize requested;
    bool resized = false, painted = false, painting = false;
    struct PendingFlush {
        QPointer<QWindow> target;
        QRegion region;
        QPoint offset;
    };
    QList<PendingFlush> pending;

    void reset()
    {
        idle.stop();
        current = nullptr;
        for (auto &s : ring) s.clear();
        if (queue) wl_event_queue_destroy(queue);
        queue = nullptr;
    }

    bool startFrame(const QRegion &dirty, const QRect &rect)
    {
        auto *w = waylandWindow();
        if (!painted || !w || !w->isExposed() || w->decoration() ||
            window()->type() != Qt::Window || window()->surfaceType() != QSurface::RasterSurface ||
            !window()->format().hasAlpha() || !display->shm() || rect.isEmpty() ||
            !qobject_cast<QApplication *>(QCoreApplication::instance()) ||
            rect.width() > 16384 || rect.height() > 16384) return false;
        if (!owner) {
            for (auto *widget : QApplication::topLevelWidgets())
                if (widget->windowHandle() == window()) { owner = widget; break; }
        }
        if (!owner || owner->windowHandle() != window() || owner->property("_mistGlass").toInt() != 1 ||
            owner->style()->objectName().compare("Mist", Qt::CaseInsensitive) != 0 ||
            !window()->findChildren<QWindow *>(Qt::FindDirectChildrenOnly).isEmpty()) return false;
        const int scale = qRound(w->scale());
        if ((scale != 1 && scale != 2) || w->scale() != scale ||
            window()->devicePixelRatio() != scale ||
            (current && current->buffer->scale() != scale)) return false;

        if (!queue) queue = wl_display_create_queue(display->wl_display());
        if (!queue || wl_display_dispatch_queue_pending(display->wl_display(), queue) < 0)
            return false;
        for (auto &s : ring) {
            if (&s == current || (s.buffer && s.buffer->busy())) continue;
            if (!s.prepare(display->shm()->object(), queue, requested * scale, scale)) return false;
            QPainter p(&s.pixels);
            p.setCompositionMode(QPainter::CompositionMode_Source);
            const QRegion missing = QRegion(rect) - dirty - s.valid;
            if (!missing.isEmpty()) {
                // ensureSize() may have selected a spare Qt buffer since
                // the last commit. Resolve its pending front-buffer damage
                // before taking the first snapshot for this resize.
                if (!current) Default::finalizeBackBuffer();
                p.setClipRegion(missing);
                p.drawImage(QPoint(), current ? current->pixels : *Default::contentSurface());
            }
            p.setClipRegion(dirty);
            p.fillRect(rect, Qt::transparent);
            // Do not resurrect cropped pixels when growing again.
            for (auto &other : ring) other.valid = (other.valid & rect) - dirty;
            s.valid = rect;
            current = &s;
            // Suppress Qt's eager allocation of another SHM backing store.
            // Default::beginPaint registers it again on handoff.
            w->setBackingStore(nullptr);
            return true;
        }
        return false;
    }

    void handoff(const QRegion &dirty, bool transient = false)
    {
        const QRect rect(QPoint(), requested);
        auto *src = current;
        current = nullptr;
        Default::beginPaint(rect);
        const QRegion keep = QRegion(rect) - dirty;
        if (!keep.isEmpty()) {
            QPainter p(Default::paintDevice());
            p.setCompositionMode(QPainter::CompositionMode_Source);
            p.setClipRegion(keep);
            p.drawImage(QPoint(), src->pixels);
        }
        if (transient) {
            // A second widget update can arrive before wl_buffer.release.
            // The fallback frame invalidates our pixels, not our allocations.
            for (auto &s : ring) s.valid = {};
            idle.start(180);
        } else {
            reset();
        }
    }

    void retire()
    {
        if (painting) { idle.start(180); return; }
        auto *w = waylandWindow();
        if (!current || !w) {
            if (!w) painted = false;
            reset();
            return;
        }
        // update() may never result in a paint (hidden or updates disabled).
        // Return the last complete image to Qt without repainting widgets.
        // Never commit the old geometry over a pending configure.
        const bool present = !resized && window()->size() == requested &&
            w->scale() == current->buffer->scale() && w->isExposed() &&
            window()->isVisible() && owner && owner->updatesEnabled();
        handoff({});
        Default::endPaint();
        if (present) Default::flush(window(), QRect(QPoint(), requested), {});
    }

public:
    Store(QWindow *w, QWaylandDisplay *d) : Default(w, d), display(d)
    {
        idle.setSingleShot(true);
        QObject::connect(&idle, &QTimer::timeout, &idle, [this] { retire(); });
        QObject::connect(d, &QWaylandDisplay::connected, &idle, [this] {
            reset();
            pending.clear();
            painted = false;
            if (owner) owner->update();
        });
    }
    ~Store() override { reset(); }

    void resize(const QSize &s, const QRegion &reg) override
    {
        resized |= requested.isValid() && requested != s;
        requested = s;
        Default::resize(s, reg);
    }
    QPaintDevice *paintDevice() override
    {
        return current ? &current->pixels : Default::paintDevice();
    }
    void beginPaint(const QRegion &r) override
    {
        const QRect rect(QPoint(), requested);
        const bool changed = std::exchange(resized, false);
        if ((changed || current) && startFrame(r, rect)) {
            if (changed) idle.start(180);
            painting = true;
            return;
        }
        if (current) {
            handoff(r, true);
            return;
        }
        if (queue && !idle.isActive()) reset();
        // Qt can also ask for static contents outside the fast path.
        // Take an owning copy before the stock store drops its old mapping.
        const QRegion keep = changed && painted ? QRegion(rect) - r : QRegion();
        QImage saved;
        if (!keep.isEmpty()) saved = Default::toImage().copy();
        Default::beginPaint(keep.isEmpty() ? r : QRegion(rect));
        if (!saved.isNull()) {
            QPainter p(Default::paintDevice());
            p.setCompositionMode(QPainter::CompositionMode_Source);
            p.setClipRegion(keep);
            p.drawImage(QPoint(), saved);
        }
        painted = true;
    }
    bool scroll(const QRegion &r, int dx, int dy) override
    {
        return !current && Default::scroll(r, dx, dy);
    }
    void endPaint() override
    {
        if (!current) { Default::endPaint(); return; }
        painting = false;
        for (const auto &f : std::exchange(pending, {}))
            if (f.target && f.target->handle()) flush(f.target, f.region, f.offset);
    }
    void flush(QWindow *win, const QRegion &r, const QPoint &o) override
    {
        // A native child may appear during painting. Do not unmap the
        // current QImage until the outer QPainter is finished with it.
        if (painting) {
            pending.append({win, r, o});
            return;
        }
        if (current && win != window()) {
            handoff({});
            Default::endPaint();
        }
        if (!current) { Default::flush(win, r, o); return; }
        if (!waylandWindow()) return;
        waylandWindow()->safeCommit(current->buffer.get(), r);
        // A burst of synchronous repaints can exhaust the ring before
        // returning to the Qt event loop. Send commits without blocking.
        wl_display_flush(display->wl_display());
    }
    QImage toImage() const override { return current ? current->pixels.copy() : Default::toImage(); }
};
} // namespace

class Platform final : public QWaylandIntegration {
public:
    Platform() : QWaylandIntegration(QStringLiteral("wayland")) {}
    void initialize() override
    {
        QWaylandIntegration::initialize();
        QCoreApplication::instance()->setProperty("_mistResizeStore", true);
    }
    bool hasCapability(Capability c) const override
    {
        return c == BackingStoreStaticContents || QWaylandIntegration::hasCapability(c);
    }
    QPlatformBackingStore *createPlatformBackingStore(QWindow *w) const override
    {
        return new Store(w, display());
    }
};

class Plugin final : public QPlatformIntegrationPlugin {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QPlatformIntegrationFactoryInterface_iid FILE "pool.json")
public:
    QPlatformIntegration *create(const QString &, const QStringList &) override
    {
        // The launcher prepends a private directory for this process only.
        // Qt has already cached its plugin paths. Do not opt in child apps.
        if (qEnvironmentVariableIsSet("MIST_RESIZE_ORIGINAL_PATH")) {
            const auto old = qgetenv("MIST_RESIZE_ORIGINAL_PATH");
            if (old.isEmpty()) qunsetenv("QT_PLUGIN_PATH");
            else qputenv("QT_PLUGIN_PATH", old);
            qunsetenv("MIST_RESIZE_ORIGINAL_PATH");
        }
        if (qstrcmp(qVersion(), QT_VERSION_STR)) return nullptr;
        auto p = std::make_unique<Platform>();
        return p->init() ? p.release() : nullptr;
    }
};
#include "pool.moc"
