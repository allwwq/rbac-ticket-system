export function start(h, render) {
  let token="", me=null, tickets=[], notice="", error=false, busy=false
  let signup=location.pathname!=="/login"
  async function api(path,data) {
    const res=await fetch("/api/"+path,{
      method:data?"POST":"GET",
      headers:{"Content-Type":"application/json",...(token?{Authorization:"Bearer "+token}:{})},
      body:data?JSON.stringify(data):undefined
    })
    if (!res.headers.get("content-type")?.includes("application/json")) throw Error("Сервер недоступен. Повторите запрос.")
    const obj=await res.json()
    if(!res.ok){
      if(res.status===401) {token="";me=null}
      throw Error(obj.message||"Ошибка сервера")
    }
    return obj
  }
  async function refresh(){
    me=await api("me")
    tickets=await api("tickets")
  }
  async function run(fn){
    if(busy)return
    busy=true; notice="";error=false
    try {await fn()} catch(e){notice=e.message;error=true}
    finally{busy=false;draw()}
  }
  const submit=fn=>e=>{
    e.preventDefault()
    const form=e.currentTarget, values=Object.fromEntries(new FormData(form))
    form.reset()
    run(()=>fn(values))
  }
  const btn=(title,fn,cls="")=>h("button",{type:fn?"button":"submit",className:cls,onClick:fn},title)
  const switchPage=()=>{
    signup=!signup;notice=""
    history.replaceState(null,"",signup?"/register":"/login")
    draw()
  }
  const auth=async data=>{
    if(signup){
      const result=await api("register",data)
      switchPage();notice=result.message
    }else{
      token=(await api("login",data)).token
      await refresh()
    }
  }
  const msg=()=>notice?h("aside",{role:"status",className:error?"bad":"ok"},notice):null
  function draw(){
    const can=p=>me.permissions.includes(p)
    render(h("main",null,
      h("header",null,h("strong",null,h("b",null,"К"),"Контур"),h("span",null,"Служба поддержки"),
        me?btn("Выйти",()=>run(async()=>{try{await api("logout",{})}finally{me=null;token=""}}),"link"):null),
      !me?h("section",{className:"auth"},
        h("small",null,"ЛИЧНЫЙ КАБИНЕТ"),
        h("h1",null,signup?"Регистрация":"Вход"),
        msg(),
        h("form",{onSubmit:submit(auth)},
          h("label",null,"Логин",h("input",{name:"login",required:true,placeholder:"alex",autoComplete:"username"})),
          h("label",null,"Пароль",h("input",{name:"password",type:"password",required:true,autoComplete:signup?"new-password":"current-password"})),
          signup?h("p",null,"От 8 до 256 символов, включая заглавную и строчную буквы, цифру и спецсимвол."):null,
          btn(signup?"Создать аккаунт":"Войти")),
        btn(signup?"Уже есть аккаунт? Войти":"Создать аккаунт",switchPage,"link")):
      h("article",null,
        h("small",null,"РАБОЧАЯ ОБЛАСТЬ"),
        h("h1",null,"Журнал заявок"),
        h("div",{className:"row"},h("strong",null,me.login),
          ...me.roles.map(r=>h("em",{key:r},r)),btn("Обновить",()=>run(refresh),"link")),
        msg(),
        h("section",null,...tickets.map(t=>h("div",{key:t.id,className:"row ticket"},
          h("span",null,"№ 0"+t.id),h("strong",null,t.title),
          h("i",{className:t.state},t.state==="open"?"Открыта":"Закрыта"),
          can("close")&&t.state==="open"?btn("Закрыть",()=>run(async()=>{
            notice=(await api("tickets/"+t.id+"/close",{})).message;await refresh()
          })) :null))),
        can("grant")?h("section",null,h("h2",null,"Назначение роли"),
          h("form",{className:"row",onSubmit:submit(async data=>{
            notice=(await api("roles",data)).message;await refresh()
          })},h("input",{required:true,name:"login",placeholder:"Логин пользователя","aria-label":"Логин пользователя"}),
          h("select",{name:"role","aria-label":"Роль"},...["moderator","admin","user"].map(r=>h("option",{key:r,value:r},r))),
          btn("Назначить"))):null)
    ))
  }
  draw()
}
