"""Local Ollama + procedural 3D cartoon story creator for Aurelora."""
from __future__ import annotations

import json
import os
import re

import requests
import streamlit as st
import streamlit.components.v1 as components

OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
MODELS_FIRST = ("qwen3:4b", "qwen2.5:3b", "llama3.2:latest")
DURATIONS = (10, 15, 20, 30)
ACTIONS = ("idle", "walk", "wave", "jump", "celebrate", "comfort", "point", "sit")
BACKGROUNDS = ("park", "classroom", "bedroom", "beach", "city", "garden")
COLOURS = ("teal", "purple", "coral", "blue", "yellow", "green", "pink")


def _models() -> list[str]:
    response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=2.5)
    response.raise_for_status()
    return [
        str(item.get("name", "")).strip()
        for item in response.json().get("models", [])
        if isinstance(item, dict) and item.get("name")
    ]


def _schema(scene_count: int) -> dict:
    return {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "character_guide": {"type": "string"},
            "characters": {
                "type": "array", "minItems": 2, "maxItems": 2,
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "colour": {"type": "string", "enum": list(COLOURS)},
                        "description": {"type": "string"},
                    },
                    "required": ["name", "colour", "description"],
                },
            },
            "scenes": {
                "type": "array", "minItems": scene_count, "maxItems": scene_count,
                "items": {
                    "type": "object",
                    "properties": {
                        "heading": {"type": "string"},
                        "caption": {"type": "string"},
                        "setting": {"type": "string"},
                        "visual_action": {"type": "string"},
                        "narration": {"type": "string"},
                        "action": {"type": "string", "enum": list(ACTIONS)},
                        "friend_action": {"type": "string", "enum": list(ACTIONS)},
                        "background": {"type": "string", "enum": list(BACKGROUNDS)},
                    },
                    "required": ["heading", "caption", "setting", "visual_action", "narration", "action", "friend_action", "background"],
                },
            },
        },
        "required": ["title", "character_guide", "characters", "scenes"],
    }


def _validate_plan(raw: object, count: int) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("The local model did not return a story object.")
    chars, scenes = raw.get("characters"), raw.get("scenes")
    if not isinstance(chars, list) or len(chars) != 2 or not isinstance(scenes, list) or len(scenes) != count:
        raise ValueError("The model returned an incomplete story. Please try again.")
    characters = []
    for i, char in enumerate(chars):
        colour = str(char.get("colour", COLOURS[i])).lower()
        if colour not in COLOURS:
            colour = COLOURS[i]
        characters.append({
            "name": str(char.get("name", "Friend")).strip()[:36] or "Friend",
            "colour": colour,
            "description": str(char.get("description", "")).strip()[:300],
        })
    clean_scenes = []
    for item in scenes:
        scene = {
            key: str(item.get(key, "")).strip()
            for key in ("heading", "caption", "setting", "visual_action", "narration")
        }
        for key, limit in (("heading", 70), ("caption", 60), ("setting", 180), ("visual_action", 400), ("narration", 250)):
            scene[key] = scene[key][:limit]
        for key, choices, fallback in (
            ("action", ACTIONS, "idle"),
            ("friend_action", ACTIONS, "idle"),
            ("background", BACKGROUNDS, "park"),
        ):
            value = str(item.get(key, fallback)).lower()
            scene[key] = value if value in choices else fallback
        if not all(scene[k] for k in ("heading", "caption", "setting", "visual_action", "narration")):
            raise ValueError("A scene is missing some story text. Please generate the story again.")
        clean_scenes.append(scene)
    return {
        "title": str(raw.get("title", "Aurelora Story")).strip()[:80] or "Aurelora Story",
        "character_guide": str(raw.get("character_guide", "")).strip()[:1000],
        "characters": characters,
        "scenes": clean_scenes,
    }


def _generate(model: str, topic: str, duration: int, style: str, language: str) -> dict:
    count = duration // 5
    schema = _schema(count)
    system = (
        "You write short, family-friendly animated cartoon stories for Aurelora. "
        "Create a clear beginning, problem, kind turning point and hopeful ending. "
        "Use two recurring child cartoon characters. Keep character appearance consistent. "
        "Avoid personal data, graphic material, diagnoses or unsafe instructions. "
        "Return only JSON matching the schema."
    )
    prompt = (
        "Story idea: " + json.dumps(topic, ensure_ascii=False) + "\n"
        + f"Duration: {duration} seconds. Make exactly {count} scenes of about five seconds each.\n"
        + f"Visual style: {style}. Narration language: {language}.\n"
        + "Each scene must have a short caption, one short narration sentence, an explicit visible action, "
        + "and a simple environment. Choose action and friend_action only from "
        + "idle, walk, wave, jump, celebrate, comfort, point, sit. Choose background only from "
        + "park, classroom, bedroom, beach, city, garden. Use two characters consistently."
    )
    response = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            "format": schema,
            "stream": False,
            "keep_alive": "10m",
            "options": {"temperature": 0.55, "num_predict": 1800, "num_ctx": 8192},
        },
        timeout=300,
    )
    response.raise_for_status()
    content = response.json().get("message", {}).get("content", "")
    try:
        raw = json.loads(content)
    except (TypeError, json.JSONDecodeError):
        match = re.search(r"\{.*\}", str(content), re.DOTALL)
        if not match:
            raise ValueError("The model response was not valid JSON.")
        raw = json.loads(match.group(0))
    return _validate_plan(raw, count)


def _html(plan: dict, duration: int) -> str:
    data = json.dumps(
        {"title": plan["title"], "characters": plan["characters"], "scenes": plan["scenes"], "duration": duration},
        ensure_ascii=False,
    ).replace("</", "<\\/")
    page = r"""<!doctype html>
<html><head><meta charset="utf-8">
<style>
body{margin:0;padding:10px;background:transparent;color:#eef5ff;font-family:Arial,sans-serif}
.shell{overflow:hidden;border:1px solid #34415d;border-radius:18px;background:#101a32}
canvas{display:block;width:100%;height:auto;aspect-ratio:16/9}
.bar{display:flex;gap:9px;align-items:center;flex-wrap:wrap;padding:12px}
button{border:0;border-radius:10px;padding:10px 15px;background:#2a3b5a;color:white;font-weight:700;cursor:pointer}
button.primary{background:linear-gradient(100deg,#087f82,#6655b8)}
button:disabled{opacity:.45;cursor:not-allowed}
small{color:#becbe0;margin-left:auto}
#status{padding:0 13px 12px;color:#c7d8f0;font-size:13px;min-height:22px}
#preview{display:none;width:calc(100% - 24px);margin:0 12px 12px}
#download{display:none;color:#a8f5df;font-weight:bold;padding:0 13px 14px;text-decoration:none}
</style></head>
<body><div class="shell">
<canvas id="screen" width="1280" height="720"></canvas>
<div class="bar">
<button class="primary" id="play">▶ Preview</button>
<button id="record">● Record & export</button>
<button id="stop" disabled>■ Stop</button>
<small>3D cartoon · 16:9 · __SECONDS__ sec</small>
</div>
<div id="status">Loading 3D scene…</div>
<video id="preview" controls playsinline></video>
<a id="download" download="aurelora-story.webm">⬇ Download animated story (WebM)</a>
</div>
<script type="module">
import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";
const S=__STORY__, W=1280, H=720, D=S.duration, EACH=D/S.scenes.length;
const canvas=document.getElementById("screen"), ctx=canvas.getContext("2d");
const status=document.getElementById("status"), playBtn=document.getElementById("play");
const recordBtn=document.getElementById("record"), stopBtn=document.getElementById("stop");
const preview=document.getElementById("preview"), download=document.getElementById("download");
const renderer=new THREE.WebGLRenderer({antialias:true,powerPreference:"low-power"});
renderer.setSize(W,H,false); renderer.setPixelRatio(1); renderer.shadowMap.enabled=true;
renderer.domElement.style.display="none"; document.body.appendChild(renderer.domElement);
const world=new THREE.Scene(); world.background=new THREE.Color("#91cbed");
world.add(new THREE.HemisphereLight(0xffffff,0x73835d,2));
const light=new THREE.DirectionalLight(0xffedcf,2.1); light.position.set(-4,8,6); light.castShadow=true; world.add(light);
const camera=new THREE.PerspectiveCamera(38,W/H,.1,100); camera.position.set(0,4.5,12); camera.lookAt(0,1.2,0);
const env=new THREE.Group(); world.add(env);
const colors={teal:0x27b7ac,purple:0x9279df,coral:0xef8a78,blue:0x4f90e7,yellow:0xeac35c,green:0x69b77a,pink:0xe28db9};
function mat(c){return new THREE.MeshStandardMaterial({color:c,roughness:.8})}
function part(g,c,x,y,z,p){const o=new THREE.Mesh(g,mat(c));o.position.set(x,y,z);o.castShadow=true;p.add(o);return o}
function person(c,x,skin,hair){
 const root=new THREE.Group(); root.position.x=x; world.add(root);
 part(new THREE.CapsuleGeometry(.35,.55,5,10),colors[c.colour]||colors.teal,0,1.05,0,root);
 const head=new THREE.Group(); head.position.y=1.82; root.add(head);
 part(new THREE.SphereGeometry(.46,24,18),skin,0,0,0,head);
 part(new THREE.SphereGeometry(.46,24,16,0,Math.PI*2,0,Math.PI*.58),hair,0,.15,-.06,head);
 for(const xEye of [-.15,.15]){part(new THREE.SphereGeometry(.075,12,10),0xffffff,xEye,-.06,.405,head);part(new THREE.SphereGeometry(.035,10,8),0x26334c,xEye+.01,-.06,.47,head)}
 const arms=[];
 for(const side of [-1,1]){const a=new THREE.Group();a.position.set(side*.39,1.32,0);root.add(a);part(new THREE.CapsuleGeometry(.10,.42,4,8),colors[c.colour]||colors.teal,0,-.25,0,a);part(new THREE.SphereGeometry(.11,12,10),skin,0,-.51,0,a);arms.push(a)}
 const legs=[];
 for(const side of [-1,1]){const l=new THREE.Group();l.position.set(side*.17,.62,0);root.add(l);part(new THREE.CapsuleGeometry(.12,.38,4,8),0x394965,0,-.25,0,l);part(new THREE.SphereGeometry(.14,12,10),0x29364b,0,-.5,.08,l);legs.push(l)}
 return {root,head,arms,legs,x};
}
const people=[person(S.characters[0],-1.5,0xf1c29f,0x49352c),person(S.characters[1],1.5,0xd99b76,0x302a45)];
function clearEnv(){while(env.children.length){const o=env.children.pop();if(o.geometry)o.geometry.dispose();if(o.material)o.material.dispose()}}
function environment(kind){
 clearEnv();
 const bg={park:["#8bc9ee",0x75b86e],garden:["#a1d7e9",0x6bbb82],classroom:["#9bbce5",0xb9c5c4],bedroom:["#b6a8e9",0xb89ba5],beach:["#8bd5ef",0xe7d59a],city:["#a9c5e8",0x9aa6b3]}[kind]||["#8bc9ee",0x75b86e];
 world.background=new THREE.Color(bg[0]);
 const floor=part(new THREE.PlaneGeometry(60,60),bg[1],0,-.18,0,env);floor.rotation.x=-Math.PI/2;
 if(kind==="park"||kind==="garden"){
  for(const x of [-5,5]){part(new THREE.CylinderGeometry(.12,.17,1.3,8),0x805437,x,.65,-2,env);part(new THREE.IcosahedronGeometry(.8,1),0x5ca86c,x,1.65,-2,env)}
 }else if(kind==="classroom"){
  part(new THREE.BoxGeometry(4.5,2,.15),0x315e68,0,2.4,-3,env);
  for(let i=-1;i<=1;i++)part(new THREE.BoxGeometry(1.2,1.4,.12),0xa9d8e9,i*3.7,2.5,-3,env);
 }else if(kind==="bedroom"){
  part(new THREE.BoxGeometry(3.4,.7,1.5),0x8475b6,-3.5,.35,-1.4,env);
 }else if(kind==="beach"){
  const sea=part(new THREE.PlaneGeometry(10,6),0x52b6d1,0,.02,-4,env);sea.rotation.x=-Math.PI/2;
  part(new THREE.ConeGeometry(.65,1.7,12),0xe7bd64,5,.8,-2,env);
 }else if(kind==="city"){
  for(let i=0;i<6;i++){const h=2+(i%3)*.7;part(new THREE.BoxGeometry(1.3,h,1),[0x8ba3c5,0xb0a0ba,0x7997ab][i%3],-6+i*2.4,h/2,-4,env)}
 }
}
function pose(p,act,t,phase){
 const wave=Math.sin(t*6+phase), walk=Math.sin(t*7+phase);
 p.root.position.x=p.x+(act==="walk"?Math.sin(t*1.2+phase)*.25:0);
 p.root.position.y=act==="jump"?Math.abs(Math.sin(t*4+phase))*.5:act==="celebrate"?Math.abs(Math.sin(t*5+phase))*.2:0;
 p.arms[0].rotation.z=.08;p.arms[1].rotation.z=-.08;p.legs[0].rotation.x=0;p.legs[1].rotation.x=0;
 if(act==="walk"){p.legs[0].rotation.x=walk*.55;p.legs[1].rotation.x=-walk*.55;p.arms[0].rotation.z=.2+walk*.3;p.arms[1].rotation.z=-.2-walk*.3}
 if(act==="wave")p.arms[1].rotation.z=-1.45+wave*.45;
 if(act==="jump"||act==="celebrate"){p.arms[0].rotation.z=2.25;p.arms[1].rotation.z=-2.25}
 if(act==="comfort")p.arms[1].rotation.z=-1.05;
 if(act==="point")p.arms[1].rotation.z=-1.8;
 if(act==="sit"){p.root.position.y=-.2;p.legs[0].rotation.x=-.7;p.legs[1].rotation.x=-.7}
 p.head.rotation.z=.03*Math.sin(t*2+phase);
}
let active=-1, playing=false, recording=false, start=0, raf=0, rec=null, chunks=[];
function round(c,x,y,w,h,r){c.beginPath();c.moveTo(x+r,y);c.arcTo(x+w,y,x+w,y+h,r);c.arcTo(x+w,y+h,x,y+h,r);c.arcTo(x,y+h,x,y,r);c.arcTo(x,y,x+w,y,r);c.closePath()}
function render(elapsed){
 const e=Math.min(elapsed,D-.001),idx=Math.min(S.scenes.length-1,Math.floor(e/EACH)),local=e-idx*EACH,item=S.scenes[idx];
 if(idx!==active){active=idx;environment(item.background);status.textContent=item.heading+" — "+item.setting}
 pose(people[0],item.action,local,0);pose(people[1],item.friend_action,local,1.5);
 camera.position.x=Math.sin(e*.18)*.18;camera.lookAt(0,1.2,0);renderer.render(world,camera);
 ctx.drawImage(renderer.domElement,0,0,W,H);
 const grad=ctx.createLinearGradient(0,0,0,H);grad.addColorStop(0,"rgba(5,15,35,.2)");grad.addColorStop(1,"rgba(5,15,35,.78)");ctx.fillStyle=grad;ctx.fillRect(0,0,W,H);
 ctx.fillStyle="white";ctx.font="bold 31px Arial";ctx.fillText(S.title,52,64);
 ctx.font="bold 18px Arial";ctx.fillStyle="#dceaff";ctx.fillText("SCENE "+(idx+1)+" / "+S.scenes.length,54,96);
 ctx.fillStyle="rgba(10,21,42,.86)";round(ctx,42,548,1196,126,20);ctx.fill();
 ctx.fillStyle="#a9f5df";ctx.font="bold 20px Arial";ctx.fillText(item.heading,68,582);
 ctx.fillStyle="white";ctx.font="bold 31px Arial";ctx.fillText(item.caption,68,624);
 ctx.fillStyle="#e5edf8";ctx.font="18px Arial";ctx.fillText(item.narration.length>105?item.narration.slice(0,102)+"…":item.narration,68,655);
 ctx.fillStyle="rgba(255,255,255,.5)";ctx.fillRect(52,706,1176,5);ctx.fillStyle="#a9f5df";ctx.fillRect(52,706,1176*Math.min(1,e/D),5);
}
function buttons(active){playBtn.disabled=active;recordBtn.disabled=active;stopBtn.disabled=!active}
function loop(now){
 if(!playing)return;const elapsed=(now-start)/1000;
 if(elapsed>=D){render(D-.001);playing=false;if(recording&&rec&&rec.state!=="inactive")rec.stop();else buttons(false);return}
 render(elapsed);raf=requestAnimationFrame(loop)
}
function begin(makeRecord){
 if(playing)return;recording=makeRecord;active=-1;start=performance.now();playing=true;buttons(true);download.style.display="none";preview.style.display="none";render(0);
 if(makeRecord){
  if(!window.MediaRecorder||!canvas.captureStream){playing=false;recording=false;buttons(false);status.textContent="Recording is not supported in this browser. Try Microsoft Edge or Chrome.";return}
  const stream=canvas.captureStream(30),mime=MediaRecorder.isTypeSupported("video/webm;codecs=vp9")?"video/webm;codecs=vp9":"video/webm";
  try{rec=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:4500000})}catch(e){rec=new MediaRecorder(stream)}
  chunks=[];rec.ondataavailable=e=>{if(e.data&&e.data.size)chunks.push(e.data)};
  rec.onstop=()=>{recording=false;buttons(false);const blob=new Blob(chunks,{type:"video/webm"}),url=URL.createObjectURL(blob);download.href=url;download.download=(S.title.toLowerCase().replace(/[^a-z0-9]+/g,"-")||"aurelora-story")+".webm";download.style.display="block";preview.src=url;preview.style.display="block";status.textContent="Video ready. Use the download link below to save your story."};
  rec.start(250);status.textContent="Recording your full story… keep this tab open.";
 }else status.textContent="Preview playing…";
 raf=requestAnimationFrame(loop)
}
document.getElementById("play").onclick=()=>begin(false);
document.getElementById("record").onclick=()=>begin(true);
document.getElementById("stop").onclick=()=>{playing=false;cancelAnimationFrame(raf);if(recording&&rec&&rec.state!=="inactive")rec.stop();else buttons(false)};
environment(S.scenes[0].background);render(0);status.textContent="Your 3D cartoon is ready. Preview it or record the full story.";
</script></body></html>"""
    return page.replace("__STORY__", data).replace("__SECONDS__", str(duration))


def render_animated_story_creator() -> None:
    st.markdown("# 🎬 Aurelora 3D Animated Story Creator")
    st.write("Create a short 3D cartoon using the AI models already installed on your computer.")
    st.caption("Ollama writes the story locally. Three.js animates the cartoon characters in your browser. No per-video AI credits are used.")

    try:
        installed = _models()
    except requests.RequestException:
        st.warning("Aurelora cannot reach Ollama at 127.0.0.1:11434.")
        st.markdown(
            "This tool must run on the **same PC** as Ollama. The public Streamlit Cloud website cannot "
            "connect to Ollama installed on your computer. On Windows, open the Aurelora project folder "
            "in Command Prompt and run the commands below."
        )
        st.code("python -m pip install -r requirements.txt\npython -m streamlit run app.py", language="bash")
        st.info("The existing cloud deployment can remain available for other Gemini-powered Aurelora features.")
        return
    if not installed:
        st.warning("Ollama is running but no models were found. Check the output of ollama list.")
        return

    default_model = next((x for wanted in MODELS_FIRST for x in installed if x == wanted), installed[0])
    st.success(f"Connected to Ollama · {len(installed)} local models detected")
    model = st.selectbox("Story-writing model", installed, index=installed.index(default_model))
    with st.form("aurelora_local_story_form"):
        topic = st.text_area("What should your story be about?", placeholder="Example: A new student feels left out, then two classmates help them feel welcome.", height=100, max_chars=1200)
        c1,c2,c3=st.columns(3)
        with c1:
            duration=st.selectbox("Story length",DURATIONS,index=1,format_func=lambda x:f"{x} seconds")
        with c2:
            style=st.selectbox("3D cartoon style",["Colourful family-film cartoon","Soft pastel 3D cartoon","Bright toy-like 3D cartoon"])
        with c3:
            language=st.selectbox("Story language",["English","Hindi","Marathi"])
        create=st.form_submit_button("✨ Create story with Ollama",type="primary",use_container_width=True)
    if create:
        if not topic.strip():
            st.warning("Please write a story idea first.")
        else:
            try:
                with st.spinner(f"{model} is planning your story and animated scenes…"):
                    plan=_generate(model,topic.strip(),int(duration),style,language)
                st.session_state["aur_local_story_plan"]=plan
                st.session_state["aur_local_story_duration"]=int(duration)
                st.session_state["aur_local_story_revision"]=int(st.session_state.get("aur_local_story_revision",0))+1
                st.success("Story created! Review the scenes below.")
            except requests.Timeout:
                st.error("The model took too long. Try a 10- or 15-second story, or use qwen2.5:3b.")
            except requests.RequestException:
                st.error("Ollama connection failed. Make sure the Ollama desktop app is running.")
            except Exception as exc:
                st.error(f"Story creation failed: {exc}")

    plan=st.session_state.get("aur_local_story_plan")
    duration=int(st.session_state.get("aur_local_story_duration",20))
    if not plan:
        st.markdown("### What your animation includes")
        st.write("Two recurring cartoon characters, scene-by-scene movement, changing 3D environments, captions and a downloadable WebM video.")
        st.info("Start with a 15-second test. The browser loads Three.js from a CDN, so an internet connection is needed for the 3D preview.")
        return

    revision=int(st.session_state.get("aur_local_story_revision",1))
    st.divider()
    st.subheader("1. Review the story")
    title=st.text_input("Story title",value=plan["title"],key=f"local_story_title_{revision}")
    guide=st.text_area("Character consistency guide",value=plan["character_guide"],height=80,key=f"local_story_guide_{revision}")
    cc1,cc2=st.columns(2)
    with cc1:
        st.markdown(f"**Main character:** {plan['characters'][0]['name']} · {plan['characters'][0]['colour'].title()}")
        st.caption(plan["characters"][0]["description"])
    with cc2:
        st.markdown(f"**Friend:** {plan['characters'][1]['name']} · {plan['characters'][1]['colour'].title()}")
        st.caption(plan["characters"][1]["description"])
    scenes=[]
    for i,item in enumerate(plan["scenes"]):
        with st.expander(f"Scene {i+1}: {item['heading']}",expanded=(i==0)):
            heading=st.text_input("Scene heading",value=item["heading"],key=f"local_heading_{revision}_{i}")
            caption=st.text_input("On-screen caption",value=item["caption"],key=f"local_caption_{revision}_{i}")
            setting=st.text_area("Setting",value=item["setting"],height=55,key=f"local_setting_{revision}_{i}")
            a,b=st.columns(2)
            with a:
                action=st.selectbox("Main character movement",ACTIONS,index=ACTIONS.index(item["action"]),key=f"local_action_{revision}_{i}")
                background=st.selectbox("3D environment",BACKGROUNDS,index=BACKGROUNDS.index(item["background"]),key=f"local_bg_{revision}_{i}")
            with b:
                friend_action=st.selectbox("Friend movement",ACTIONS,index=ACTIONS.index(item["friend_action"]),key=f"local_friend_{revision}_{i}")
            visual_action=st.text_area("What happens",value=item["visual_action"],height=65,key=f"local_visual_{revision}_{i}")
            narration=st.text_area("Narration text (shown as a caption)",value=item["narration"],height=60,key=f"local_narration_{revision}_{i}")
            scenes.append({"heading":heading.strip(),"caption":caption.strip(),"setting":setting.strip(),"visual_action":visual_action.strip(),"narration":narration.strip(),"action":action,"friend_action":friend_action,"background":background})
    edited={"title":title.strip(),"character_guide":guide.strip(),"characters":plan["characters"],"scenes":scenes}
    if not edited["title"] or not edited["character_guide"] or any(not all(s[k] for k in ("heading","caption","setting","visual_action","narration")) for s in scenes):
        st.warning("Please complete every scene before previewing.")
        return
    st.divider()
    st.subheader("2. Preview and export")
    st.caption("Preview the cartoon, then choose Record & export to save the complete story video.")
    components.html(_html(edited,duration),height=660,scrolling=False)
    st.caption("The first export is WebM with captions and no spoken audio. This is a procedural 3D cartoon renderer, not a diffusion video generator. Ollama plans the story; Three.js renders the moving characters and environments.")
