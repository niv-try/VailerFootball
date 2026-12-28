// הדפים המקומיים בלבד מקבלים גישה לפעולות החלון
const{contextBridge,ipcRenderer}=require('electron');if(/^(file:|http:\/\/localhost)/.test(location.href)){const o={};for(const k of['host','join','home','quit','full','import','wipe','unreal'])o[k]=(...a)=>ipcRenderer.invoke(k,...a);contextBridge.exposeInMainWorld('vailer',o)}
