"""Free, browser-rendered cartoon video maker for Aurelora.

No video-generation API, provider credits, GPU server, or local Ollama install is used.
Each visitor's browser renders and records the animation as WebM.
"""
from __future__ import annotations

import json
import streamlit as st

THEMES = (
    "Kindness",
    "Friendship",
    "Online safety",
    "Cyberbullying awareness",
    "Teamwork",
    "Confidence",
)
DURATIONS = (15, 20, 30)
CHARACTER_COLOURS = ("#38b7ad", "#9277df", "#ed927e", "#4d91df", "#e9bd55", "#70b87c")


def _clean_name(value: str, fallback: str) -> str:
    name = " ".join(str(value or "").split())
    return name[:22] if name else fallback


def _theme_scenes(theme: str) -> list[dict[str, str]]:
    templates = {
        "Kindness": [
            ("A quiet moment", "One friend notices someone sitting alone.", "park", "sit", "idle", "Sometimes someone just needs to be noticed."),
            ("A kind hello", "A friendly wave makes the first move.", "park", "wave", "wave", "A small hello can make a big difference."),
            ("An open invitation", "The friends invite each other to join the game.", "park", "point", "celebrate", "Kindness helps everyone feel included."),
            ("A brighter day", "Everyone shares a happy moment together.", "garden", "celebrate", "celebrate", "A little kindness can brighten the whole day."),
            ("Pass it on", "The friends welcome someone new into the group.", "garden", "wave", "wave", "Kindness grows when we pass it on."),
            ("Together is better", "The friends walk forward side by side.", "park", "walk", "walk", "Choose kindness, every day."),
        ],
        "Friendship": [
            ("A new face", "A new friend arrives and looks around shyly.", "school", "idle", "sit", "Making a friend can feel a little scary."),
            ("The first hello", "A classmate smiles and waves.", "school", "wave", "wave", "A warm hello is a lovely place to start."),
            ("Finding common ground", "They discover they both enjoy the same game.", "playground", "point", "jump", "Shared interests help friendships grow."),
            ("A helping hand", "One friend helps the other pick up a dropped book.", "classroom", "comfort", "idle", "Good friends show up for each other."),
            ("A team of two", "They work together and celebrate their progress.", "classroom", "celebrate", "celebrate", "Friendship is built with care and trust."),
            ("Side by side", "The friends walk together with a smile.", "park", "walk", "walk", "The best friendships make room for everyone."),
        ],
        "Online safety": [
            ("A new message", "A character receives an unexpected message on a phone.", "bedroom", "think", "idle", "Not every message needs an instant reply."),
            ("Pause and check", "They pause and look carefully at the sender.", "bedroom", "point", "think", "Pause before clicking a link or sharing details."),
            ("Ask someone trusted", "They ask a trusted adult for help checking it.", "home", "wave", "comfort", "It is smart to ask when something feels unsure."),
            ("Choose safely", "They close the suspicious message and step away.", "home", "celebrate", "wave", "Protect your information and trust your instincts."),
            ("Share the reminder", "They remind a friend to check links too.", "school", "point", "wave", "A safer internet starts with thoughtful choices."),
            ("Stay in control", "The friends enjoy their devices responsibly.", "park", "celebrate", "celebrate", "Think before you tap."),
        ],
        "Cyberbullying awareness": [
            ("An unkind comment", "A character sees a hurtful comment on a screen.", "bedroom", "think", "idle", "Unkind online words can hurt in real life."),
            ("Take a breath", "They pause instead of replying angrily.", "bedroom", "comfort", "idle", "You do not have to respond to hurtful messages."),
            ("Save and report", "They choose to save the evidence and report it.", "bedroom", "point", "wave", "Use block and report tools when needed."),
            ("Find support", "They speak with a trusted adult.", "home", "wave", "comfort", "You do not have to handle it alone."),
            ("Show support", "A friend listens and stands beside them.", "park", "comfort", "wave", "Support and kindness can make a difference."),
            ("Choose respect", "The friends share a positive message together.", "park", "celebrate", "celebrate", "Think before you post. Treat people with respect."),
        ],
        "Teamwork": [
            ("A big challenge", "Two friends look at a project they need to finish.", "classroom", "think", "think", "Some challenges are easier together."),
            ("Share ideas", "Each friend points out one useful idea.", "classroom", "point", "point", "Every voice can bring a good idea."),
            ("Work together", "They take turns and help one another.", "classroom", "walk", "comfort", "Teamwork means listening and sharing."),
            ("A small setback", "A piece falls, but they try again.", "classroom", "comfort", "wave", "Mistakes are part of learning."),
            ("Success together", "They finish the project and celebrate.", "school", "celebrate", "celebrate", "We can do more when we work together."),
            ("Celebrate the team", "The friends invite others to join next time.", "park", "wave", "wave", "A good team makes space for everyone."),
        ],
        "Confidence": [
            ("A little nervous", "A character feels unsure before trying something new.", "school", "think", "idle", "Trying something new can feel difficult."),
            ("One deep breath", "They pause, breathe and gather courage.", "school", "comfort", "wave", "Take a breath and begin at your own pace."),
            ("Give it a try", "They take the first small step.", "classroom", "walk", "wave", "Courage starts with one small step."),
            ("Keep practising", "They try again and improve a little.", "classroom", "point", "celebrate", "Practice helps confidence grow."),
            ("A proud moment", "They finish and smile with pride.", "school", "celebrate", "wave", "You can be proud of your effort."),
            ("Cheer others on", "They encourage a friend to try too.", "park", "wave", "celebrate", "Believe in yourself and encourage others."),
        ],
    }
    return templates.get(theme, templates["Kindness"])


def _build_story(topic: str, theme: str, first_name: str, second_name: str, duration: int) -> dict:
    names = [_clean_name(first_name, "Ari"), _clean_name(second_name, "Mira")]
    beats = _theme_scenes(theme)
    count = duration // 5
    selected = beats[:count]
    scenes = []
    for index, (heading, action_text, setting, action_a, action_b, caption) in enumerate(selected):
        scenes.append({
            "heading": heading,
            "action_text": action_text,
            "setting": setting,
            "action_a": action_a,
            "action_b": action_b,
            "caption": caption,
            "narration": f"{names[0]} and {names[1]}: {caption}",
        })
    short_topic = " ".join((topic or "").split())[:76]
    title = short_topic if short_topic else f"A {theme.lower()} story"
    return {
        "title": title,
        "topic": short_topic,
        "theme": theme,
        "duration": duration,
        "names": names,
        "colours": [CHARACTER_COLOURS[0], CHARACTER_COLOURS[1]],
        "scenes": scenes,
    }


def _render_html(story: dict) -> str:
    safe_data = json.dumps(story, ensure_ascii=True, separators=(",", ":"))
    safe_data = safe_data.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    page = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
*{box-sizing:border-box}
body{margin:0;padding:10px;background:transparent;color:#edf3ff;font-family:Inter,system-ui,Arial,sans-serif}
.shell{overflow:hidden;border:1px solid rgba(145,172,220,.28);border-radius:19px;background:#101a32;box-shadow:0 12px 32px rgba(0,0,0,.18)}
canvas{display:block;width:100%;height:auto;aspect-ratio:16/9;background:#91cbee}
.controls{display:flex;gap:9px;align-items:center;flex-wrap:wrap;padding:12px}
button{border:1px solid rgba(230,239,255,.16);border-radius:10px;padding:10px 14px;background:#293b5b;color:#fff;font-weight:700;cursor:pointer}
button.primary{border:0;background:linear-gradient(100deg,#078b86,#6655b8)}
button:disabled{opacity:.42;cursor:not-allowed}
.status{padding:0 14px 12px;color:#c8d6ea;font-size:13px;min-height:29px}
small{margin-left:auto;color:#aebed5}
video{display:none;width:calc(100% - 24px);margin:0 12px 12px;border-radius:11px;background:#000}
.download{display:none;padding:0 14px 15px;color:#a8f5df;font-weight:750;text-decoration:none}
.note{padding:0 14px 12px;color:#9eafc9;font-size:11px}
</style>
</head>
<body>
<div class="shell">
<canvas id="film" width="1280" height="720"></canvas>
<div class="controls">
<button class="primary" id="previewBtn">▶ Preview</button>
<button id="recordBtn">● Create video</button>
<button id="stopBtn" disabled>■ Stop</button>
<small>Cartoon animation · 16:9 · __DURATION__ sec</small>
</div>
<div class="status" id="status">Your story is ready to preview.</div>
<video id="videoPreview" controls playsinline></video>
<a class="download" id="downloadLink">⬇ Download your video</a>
<div class="note">Made in your browser. Video rendering does not use AI video credits.</div>
</div>
<script>
(function(){
"use strict";
const STORY=__STORY__, canvas=document.getElementById("film"),ctx=canvas.getContext("2d");
const status=document.getElementById("status"),previewBtn=document.getElementById("previewBtn");
const recordBtn=document.getElementById("recordBtn"),stopBtn=document.getElementById("stopBtn");
const video=document.getElementById("videoPreview"),download=document.getElementById("downloadLink");
const W=canvas.width,H=canvas.height,SCENE=STORY.duration/STORY.scenes.length;
const palettes={
park:["#8bd0ed","#76b86c"],garden:["#b2e3dc","#69b982"],school:["#a9c9ea","#b8c8d5"],
playground:["#9bd4ef","#79c078"],classroom:["#b6cdea","#c6c3a7"],bedroom:["#b7a8e8","#b99fa7"],
home:["#c5b8eb","#c4b4a1"]
};
let active=-1,playing=false,recording=false,start=0,frame=0,recorder=null,chunks=[],objectUrl=null;

function rounded(c,x,y,w,h,r){c.beginPath();c.moveTo(x+r,y);c.arcTo(x+w,y,x+w,y+h,r);c.arcTo(x+w,y+h,x,y+h,r);c.arcTo(x,y+h,x,y,r);c.arcTo(x,y,x+w,y,r);c.closePath()}
function ellipse(x,y,rx,ry,colour){ctx.fillStyle=colour;ctx.beginPath();ctx.ellipse(x,y,rx,ry,0,0,Math.PI*2);ctx.fill()}
function line(x1,y1,x2,y2,width,colour){ctx.strokeStyle=colour;ctx.lineWidth=width;ctx.lineCap="round";ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke()}
function background(kind,t){
 const p=palettes[kind]||palettes.park,grad=ctx.createLinearGradient(0,0,0,H);
 grad.addColorStop(0,p[0]);grad.addColorStop(.7,"#e8eff3");grad.addColorStop(1,p[1]);
 ctx.fillStyle=grad;ctx.fillRect(0,0,W,H);
 ellipse(1060,125,54,54,"#ffe5a0");
 for(let i=0;i<4;i++){
  let x=(130+i*330-(t*10)%1400+1400)%1400-60,y=110+(i%2)*70;
  ellipse(x,y,52,17,"rgba(255,255,255,.55)");ellipse(x+34,y-10,35,20,"rgba(255,255,255,.55)");ellipse(x+62,y,43,16,"rgba(255,255,255,.55)");
 }
 ctx.fillStyle=p[1];ctx.fillRect(0,475,W,245);
 if(["park","garden","playground"].includes(kind)){
  for(let i=0;i<5;i++){
   let x=80+i*285;
   line(x,490,x,350,18,"#80563a");ellipse(x,335,72,76,i%2?"#55a56b":"#64b579");ellipse(x-28,304,36,36,"#81c985");
  }
 }else if(["school","classroom"].includes(kind)){
  ctx.fillStyle="#e7d5b9";ctx.fillRect(120,250,1040,230);
  ctx.fillStyle="#6f87a7";ctx.fillRect(180,285,170,145);ctx.fillRect(930,285,170,145);
  ctx.fillStyle="#7e684e";ctx.fillRect(0,465,W,18);
  if(kind==="classroom"){ctx.fillStyle="#38716f";ctx.fillRect(410,270,460,145);ctx.fillStyle="#fff";ctx.font="bold 30px Arial";ctx.fillText("WELCOME!",540,350)}
 }else if(kind==="bedroom"||kind==="home"){
  ctx.fillStyle="#8977ae";ctx.fillRect(150,380,340,115);ctx.fillStyle="#f6e8dd";ctx.fillRect(175,345,130,55);
  ctx.fillStyle="#806b9d";ctx.fillRect(920,210,210,270);
 }
}
function drawCharacter(x,y,colour,name,action,t,phase){
 const skin="#e9b58f",hair=phase?"#382e46":"#4a352c",shirt=colour;
 let bob=action==="jump"?Math.abs(Math.sin(t*5+phase))*34:action==="celebrate"?Math.abs(Math.sin(t*6+phase))*12:Math.sin(t*3+phase)*3;
 let px=x+(action==="walk"?Math.sin(t*2+phase)*35:0),py=y-bob;
 const walk=Math.sin(t*8+phase),wave=Math.sin(t*8+phase);
 // shadow and shoes
 ellipse(px,535,73,14,"rgba(24,42,55,.18)");
 // legs
 let leftLeg=action==="walk"?walk*28:0,rightLeg=-leftLeg;
 line(px-18,py+112,px-22+leftLeg,py+176,18,"#35445c");
 line(px+18,py+112,px+22+rightLeg,py+176,18,"#35445c");
 ellipse(px-22+leftLeg,py+180,22,10,"#26374f");ellipse(px+22+rightLeg,py+180,22,10,"#26374f");
 // torso
 const body=ctx.createLinearGradient(px-45,py+50,px+50,py+145);body.addColorStop(0,shirt);body.addColorStop(1,"#ffffff");
 ctx.fillStyle=body;rounded(ctx,px-42,py+45,84,92,22);ctx.fill();
 // arms
 let la=action==="wave"?-1.3:action==="celebrate"||action==="jump"?-1.7:action==="comfort"?-.5:action==="point"?-.95:action==="walk"?walk*.45:.18;
 let ra=action==="wave"?-1.5+wave*.25:action==="celebrate"||action==="jump"?1.7:action==="comfort"?1.0:action==="point"?1.4:action==="walk"?-walk*.45:-.18;
 const arm=(side,angle)=>{
  let sx=px+side*37,sy=py+66;
  let ex=sx+Math.sin(angle)*65,ey=sy+Math.cos(angle)*65;
  line(sx,sy,ex,ey,17,shirt);ellipse(ex,ey,11,11,skin);
 };
 arm(-1,la);arm(1,ra);
 // head
 ellipse(px,py+8,48,52,skin);
 ctx.fillStyle=hair;ctx.beginPath();ctx.arc(px,py-2,49,Math.PI,Math.PI*2);ctx.lineTo(px+47,py+3);ctx.quadraticCurveTo(px+25,py-12,px,py+2);ctx.quadraticCurveTo(px-25,py-12,px-47,py+3);ctx.fill();
 ellipse(px-17,py+9,5,7,"#273347");ellipse(px+17,py+9,5,7,"#273347");
 ctx.strokeStyle="#934c50";ctx.lineWidth=3;ctx.beginPath();ctx.arc(px,py+22,13,.15,Math.PI-.15);ctx.stroke();
 // name tag
 ctx.fillStyle="rgba(13,28,49,.72)";rounded(ctx,px-65,py-65,130,28,12);ctx.fill();
 ctx.fillStyle="#fff";ctx.font="bold 16px Arial";ctx.textAlign="center";ctx.fillText(name,px,py-45);ctx.textAlign="left";
}
function drawScene(elapsed){
 const safe=Math.min(elapsed,STORY.duration-.001),index=Math.min(STORY.scenes.length-1,Math.floor(safe/SCENE)),local=safe-index*SCENE;
 const scene=STORY.scenes[index];
 if(index!==active){active=index;status.textContent=scene.heading+" — "+scene.action_text}
 background(scene.setting,local);
 const actionA=scene.action_a,actionB=scene.action_b;
 drawCharacter(460,300,STORY.colours[0],STORY.names[0],actionA,local,0);
 drawCharacter(805,300,STORY.colours[1],STORY.names[1],actionB,local,1.4);
 // title and scene badge
 ctx.fillStyle="rgba(12,28,52,.68)";rounded(ctx,44,36,710,75,18);ctx.fill();
 ctx.fillStyle="#fff";ctx.font="bold 30px Arial";ctx.fillText(STORY.title,68,83);
 ctx.fillStyle="rgba(12,28,52,.86)";rounded(ctx,42,555,1196,120,22);ctx.fill();
 ctx.fillStyle="#a8f5df";ctx.font="bold 20px Arial";ctx.fillText("SCENE "+(index+1)+" / "+STORY.scenes.length+"  ·  "+STORY.theme.toUpperCase(),70,590);
 ctx.fillStyle="#fff";ctx.font="bold 31px Arial";ctx.fillText(scene.heading,70,630);
 ctx.fillStyle="#e1eaf7";ctx.font="20px Arial";ctx.fillText(scene.caption,70,660);
 ctx.fillStyle="rgba(255,255,255,.4)";ctx.fillRect(52,704,1176,5);ctx.fillStyle="#a7f2df";ctx.fillRect(52,704,1176*Math.min(1,safe/STORY.duration),5);
}
function setButtons(activeState){previewBtn.disabled=activeState;recordBtn.disabled=activeState;stopBtn.disabled=!activeState}
function tick(now){
 if(!playing)return;
 const elapsed=(now-start)/1000;
 if(elapsed>=STORY.duration){drawScene(STORY.duration-.001);playing=false;if(recording&&recorder&&recorder.state!=="inactive")recorder.stop();else setButtons(false);return}
 drawScene(elapsed);frame=requestAnimationFrame(tick);
}
function begin(makeRecording){
 if(playing)return;
 if(objectUrl){URL.revokeObjectURL(objectUrl);objectUrl=null}
 download.style.display="none";video.style.display="none";active=-1;playing=true;recording=makeRecording;start=performance.now();setButtons(true);drawScene(0);
 if(makeRecording){
  if(!window.MediaRecorder||!canvas.captureStream){playing=false;recording=false;setButtons(false);status.textContent="Your browser does not support video recording. Please try Chrome or Edge.";return}
  const stream=canvas.captureStream(30);
  const mimeTypes=["video/webm;codecs=vp9","video/webm;codecs=vp8","video/webm","video/mp4"];
  const mime=mimeTypes.find(type=>MediaRecorder.isTypeSupported(type))||"";
  try{recorder=mime?new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:4500000}):new MediaRecorder(stream)}catch(err){recorder=new MediaRecorder(stream)}
  chunks=[];recorder.ondataavailable=e=>{if(e.data&&e.data.size)chunks.push(e.data)};
  recorder.onstop=()=>{
   recording=false;setButtons(false);
   const type=recorder.mimeType||"video/webm",blob=new Blob(chunks,{type});
   objectUrl=URL.createObjectURL(blob);download.href=objectUrl;
   const extension=type.includes("mp4")?"mp4":"webm";
   download.download="aurelora-"+STORY.theme.toLowerCase().replace(/[^a-z0-9]+/g,"-")+"."+extension;
   download.textContent="⬇ Download your video ("+extension.toUpperCase()+")";download.style.display="block";
   video.src=objectUrl;video.style.display="block";status.textContent="Your cartoon video is ready. Download it below.";
  };
  recorder.start(250);status.textContent="Creating your video in this browser… please keep this tab open.";
 }else status.textContent="Playing preview…";
 frame=requestAnimationFrame(tick);
}
previewBtn.addEventListener("click",()=>begin(false));
recordBtn.addEventListener("click",()=>begin(true));
stopBtn.addEventListener("click",()=>{playing=false;cancelAnimationFrame(frame);if(recording&&recorder&&recorder.state!=="inactive")recorder.stop();else setButtons(false)});
drawScene(0);
})();
</script>
</body>
</html>"""
    return page.replace("__STORY__", safe_data).replace("__DURATION__", str(story["duration"]))


def render_free_cartoon_creator() -> None:
    """Show the no-credit, client-side cartoon creator to public Aurelora visitors."""
    st.markdown("# 🎨 Free Cartoon Video Maker")
    st.write("Create and download short animated cartoon videos directly in your browser.")
    st.caption("No video API keys, Ollama installation, provider credits or video-generation quotas. The animation is template-driven and rendered on the viewer's device.")

    with st.form("aurelora_free_cartoon_form"):
        topic = st.text_input(
            "Give your video a title or idea",
            placeholder="Example: A small act of kindness makes a new student feel welcome",
            max_chars=76,
        )
        theme = st.selectbox("Choose a story theme", THEMES, index=0)
        left, right = st.columns(2)
        with left:
            first_name = st.text_input("Character 1 name", value="Ari", max_chars=22)
        with right:
            second_name = st.text_input("Character 2 name", value="Mira", max_chars=22)
        duration = st.selectbox("Video duration", DURATIONS, index=1, format_func=lambda x: f"{x} seconds")
        create = st.form_submit_button("✨ Build my free cartoon", type="primary", use_container_width=True)

    if create:
        story = _build_story(topic, theme, first_name, second_name, int(duration))
        st.session_state["aurelora_free_cartoon_story"] = story
        st.success("Your cartoon storyboard is ready. Preview it, then record the video.")

    story = st.session_state.get("aurelora_free_cartoon_story")
    if not story:
        st.markdown("### What you can create")
        st.write("Short cartoons about kindness, friendship, online safety, cyberbullying awareness, teamwork and confidence. Pick two fictional character names and a duration.")
        st.info("The free maker creates template-driven cartoon stories. It does not generate photorealistic AI footage or spoken narration.")
        return

    st.divider()
    st.subheader("Preview and export")
    st.caption("Select Preview to watch the animation. Select Create video to record and download the complete cartoon.")
    st.iframe(_render_html(story), height=650, alt="Free cartoon video preview and recorder")
    st.caption("Video rendering runs in each visitor's browser. There is no per-video generation charge to Aurelora. The browser must support canvas recording; Chrome and Edge on desktop are recommended.")
