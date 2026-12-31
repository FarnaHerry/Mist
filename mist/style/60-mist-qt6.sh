# User-local Qt 6 style plugin. Keep any other Qt plugin paths.
if [ -f "$HOME/.local/lib/mist/qt6/plugins/styles/libmiststyle.so" ]; then
    case ":${QT_PLUGIN_PATH:-}:" in
        *":$HOME/.local/lib/mist/qt6/plugins:"*) ;;
        *) export QT_PLUGIN_PATH="$HOME/.local/lib/mist/qt6/plugins${QT_PLUGIN_PATH:+:$QT_PLUGIN_PATH}" ;;
    esac
fi
