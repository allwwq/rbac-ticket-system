import {start} from "./ui.js"
function element(tag,props,...children){
  const node=document.createElement(tag)
  for(const [k,v] of Object.entries(props||{})){
    if(k==="key"||v==null) continue
    if(k.startsWith("on"))node.addEventListener(k.slice(2).toLowerCase(),v)
    else node.setAttribute(k==="className"?"class":k,v)
  }
  for(const child of children)if(child!=null)node.append(child)
  return node
}
start(element,tree=>document.getElementById("app").replaceChildren(tree))
