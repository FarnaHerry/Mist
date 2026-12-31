for(const w of workspace.windowList()){
 if (!w.caption.startsWith("StackTest")) continue;
 const i=Number(w.caption.slice(9,10))-1;
 w.frameGeometry={x:98+i*116,y:72+i*59,width:w.frameGeometry.width,height:w.frameGeometry.height};
}
