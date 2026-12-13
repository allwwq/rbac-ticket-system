import React from "react"
import {createRoot} from "react-dom/client"
import {start} from "./ui.js"
const root=createRoot(document.getElementById("app"))
start(React.createElement, tree=>root.render(tree))
