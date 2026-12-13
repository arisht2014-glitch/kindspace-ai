"""Aurelora Video Maker: richer 2.5D cartoons with downloadable spoken narration.

This module is browser-rendered, so every visitor uses their own device for video frames.

Video frames are rendered in each visitor's browser. Optional speech is created
with edge-tts, then mixed into the browser MediaRecorder stream so the exported
WebM contains both video and narration audio.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import tempfile
from pathlib import Path

import edge_tts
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
VOICE_OPTIONS = {
    "Neerja · Indian English · Female": "en-IN-NeerjaNeural",
    "Prabhat · Indian English · Male": "en-IN-PrabhatNeural",
}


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
    selected = _theme_scenes(theme)[: duration // 5]
    scenes = []
    for heading, action_text, setting, action_a, action_b, caption in selected:
        scenes.append({
            "heading": heading,
            "action_text": action_text,
            "setting": setting,
            "action_a": action_a,
            "action_b": action_b,
            "caption": caption,
            "narration": f"{names[0]} and {names[1]}. {caption}",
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


def _story_signature(story: dict, voice: str) -> str:
    payload = json.dumps({"story": story, "voice": voice}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _generate_narration(story: dict, voice: str) -> list[str]:
    """Generate one MP3 voice clip per scene using an online neural TTS voice."""
    async def build_clips(folder: Path) -> list[str]:
        encoded_clips: list[str] = []
        for index, scene in enumerate(story["scenes"], start=1):
            text = " ".join(str(scene["narration"]).split())[:350]
            if not text:
                text = str(scene["caption"])
            target = folder / f"scene_{index:02d}.mp3"
            communicator = edge_tts.Communicate(text=text, voice=voice, rate="+8%")
            await asyncio.wait_for(communicator.save(str(target)), timeout=45)
            if not target.exists() or target.stat().st_size < 500:
                raise RuntimeError(f"The speech service returned an empty audio clip for scene {index}.")
            encoded_clips.append(base64.b64encode(target.read_bytes()).decode("ascii"))
        return encoded_clips

    with tempfile.TemporaryDirectory(prefix="aurelora_voice_") as temporary:
        return asyncio.run(build_clips(Path(temporary)))


def _render_html(story: dict, narration_clips: list[str] | None = None) -> str:
    safe_data = json.dumps(story, ensure_ascii=True, separators=(",", ":"))
    safe_data = safe_data.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    safe_audio = json.dumps(narration_clips or [], separators=(",", ":"))
    page = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
*{box-sizing:border-box}
body{margin:0;padding:10px;background:transparent;color:#edf3ff;font-family:Inter,system-ui,Arial,sans-serif}
.shell{overflow:hidden;border:1px solid rgba(145,172,220,.28);border-radius:19px;background:#101a32;box-shadow:0 12px 32px rgba(0,0,0,.2)}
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
<small>2.5D storybook · 16:9 · __DURATION__ sec</small>
</div>
<div class="status" id="status">Your story is ready to preview.</div>
<video id="videoPreview" controls playsinline></video>
<a class="download" id="downloadLink">⬇ Download your video</a>
<div class="note">Narration is mixed into the recording when enabled. Keep this tab open until export finishes.</div>
</div>
<script>
(function(){
"use strict";
const STORY=__STORY__, AUDIO_CLIPS=__AUDIO__;
const canvas=document.getElementById("film"),ctx=canvas.getContext("2d");
const status=document.getElementById("status"),previewBtn=document.getElementById("previewBtn");
const recordBtn=document.getElementById("recordBtn"),stopBtn=document.getElementById("stopBtn");
const video=document.getElementById("videoPreview"),download=document.getElementById("downloadLink");
const W=canvas.width,H=canvas.height,SCENE=STORY.duration/STORY.scenes.length;
const palettes={
 park:["#8fc9e7","#79b87b","#d2e4ce"],garden:["#b2dfdc","#73b983","#dce8cb"],
 school:["#a8c8e7","#b8c8d5","#e2d8c3"],playground:["#a3d4ee","#80bd7d","#e7dfc0"],
 classroom:["#b7cee4","#c7c0a6","#c4a77c"],bedroom:["#b7a8e8","#b99fa7","#d8c9bd"],
 home:["#c5b8eb","#c4b4a1","#e8d9c5"]
};
let active=-1,playing=false,recording=false,start=0,frame=0,recorder=null,chunks=[],objectUrl=null;
let audioContext=null,audioDestination=null,decodedClips=[],currentVoice=null;

function rounded(c,x,y,w,h,r){c.beginPath();c.moveTo(x+r,y);c.arcTo(x+w,y,x+w,y+h,r);c.arcTo(x+w,y+h,x,y+h,r);c.arcTo(x,y+h,x,y,r);c.arcTo(x,y,x+w,y,r);c.closePath()}
function ellipse(x,y,rx,ry,colour){ctx.fillStyle=colour;ctx.beginPath();ctx.ellipse(x,y,rx,ry,0,0,Math.PI*2);ctx.fill()}
function strokePath(points,width,colour){ctx.strokeStyle=colour;ctx.lineWidth=width;ctx.lineCap="round";ctx.lineJoin="round";ctx.beginPath();ctx.moveTo(points[0][0],points[0][1]);for(let i=1;i<points.length;i++)ctx.lineTo(points[i][0],points[i][1]);ctx.stroke()}
function makeGradient(x1,y1,x2,y2,stops){const g=ctx.createLinearGradient(x1,y1,x2,y2);stops.forEach(s=>g.addColorStop(s[0],s[1]));return g}
function cloud(x,y,s){ellipse(x,y,45*s,17*s,"rgba(255,255,255,.72)");ellipse(x+28*s,y-11*s,32*s,23*s,"rgba(255,255,255,.76)");ellipse(x+57*s,y,42*s,18*s,"rgba(255,255,255,.7)")}
function tree(x,base,scale,shade){
 const trunk=makeGradient(x-12,base-150,x+18,base,[[0,"#a97a52"],[.55,"#795137"],[1,"#4e3a2c"]]);
 ctx.fillStyle=trunk;rounded(ctx,x-13*scale,base-150*scale,26*scale,155*scale,8*scale);ctx.fill();
 for(let i=0;i<8;i++){const a=i*1.7;const cx=x+Math.cos(a)*34*scale,cy=base-172*scale+Math.sin(a)*27*scale;const r=(31+(i%3)*8)*scale;const g=makeGradient(cx-r,cy-r,cx+r,cy+r,[[0,"#9bd18d"],[.5,shade],[1,"#347b53"]]);ellipse(cx,cy,r,r*.87,g)}
}
function background(kind,t){
 const p=palettes[kind]||palettes.park;
 const sky=makeGradient(0,0,0,H,[[0,p[0]],[.58,"#e7edf0"],[1,p[1]]]);
 ctx.fillStyle=sky;ctx.fillRect(0,0,W,H);
 const sun=ctx.createRadialGradient(1060,135,8,1060,135,120);sun.addColorStop(0,"rgba(255,249,220,.9)");sun.addColorStop(1,"rgba(255,249,220,0)");
 ctx.fillStyle=sun;ctx.fillRect(900,0,320,300);ellipse(1060,135,45,45,"#fff0ba");
 for(let i=0;i<4;i++){const x=(100+i*360-(t*7)%1550+1550)%1550-80;cloud(x,100+(i%2)*58,.8+(i%3)*.1)}
 if(["park","garden","playground"].includes(kind)){
  // Distant rolling hills and layered ground
  ctx.fillStyle="#b6d9c1";ctx.beginPath();ctx.moveTo(0,380);ctx.quadraticCurveTo(230,265,430,370);ctx.quadraticCurveTo(770,230,1000,365);ctx.quadraticCurveTo(1160,285,1280,365);ctx.lineTo(1280,720);ctx.lineTo(0,720);ctx.fill();
  const ground=makeGradient(0,390,0,720,[[0,p[1]],[.7,"#659e65"],[1,"#477b52"]]);ctx.fillStyle=ground;ctx.fillRect(0,390,W,330);
  // A light winding path gives the landscape depth
  ctx.fillStyle="#d8c7a3";ctx.beginPath();ctx.moveTo(470,720);ctx.quadraticCurveTo(550,570,615,510);ctx.quadraticCurveTo(700,460,785,720);ctx.fill();
  tree(95,450,1.05,"#5a9d66");tree(1160,455,1.12,"#4f995f");tree(260,440,.68,"#70b77a");
  for(let i=0;i<10;i++){const x=40+i*130;ellipse(x,490+(i%3)*12,5,5,i%2?"#f6d48a":"#efb8c9")}
 }else if(["school","classroom"].includes(kind)){
  ctx.fillStyle="#e6d8c1";ctx.fillRect(110,215,1060,300);
  ctx.fillStyle="#c9b99f";ctx.fillRect(110,215,1060,24);
  // windows with layered panes and reflections
  for(const x of [165,935]){
   ctx.fillStyle="#5d7895";rounded(ctx,x,275,180,170,12);ctx.fill();
   ctx.fillStyle="#b5d7e8";ctx.fillRect(x+9,284,162,152);
   ctx.fillStyle="rgba(255,255,255,.34)";ctx.fillRect(x+15,290,52,135);
   strokePath([[x+90,284],[x+90,436]],7,"#6d8398");strokePath([[x+9,360],[x+171,360]],7,"#6d8398");
  }
  if(kind==="classroom"){
   ctx.fillStyle="#477a74";rounded(ctx,415,260,450,160,10);ctx.fill();
   ctx.fillStyle="#f4f1da";ctx.font="bold 34px Georgia";ctx.fillText("WELCOME!",535,350);
   ctx.fillStyle="#8a6a4a";ctx.fillRect(0,495,W,225);
   for(let x of [230,1030]){ctx.fillStyle="#9c724d";ctx.fillRect(x-55,442,110,14);ctx.fillRect(x-44,456,9,58);ctx.fillRect(x+35,456,9,58)}
  }else{
   ctx.fillStyle="#8b6e55";ctx.fillRect(0,495,W,225);
  }
 }else{
  ctx.fillStyle="#e7daca";ctx.fillRect(0,430,W,290);
  if(kind==="bedroom"||kind==="home"){
   ctx.fillStyle="#79678f";rounded(ctx,125,365,360,145,22);ctx.fill();
   ctx.fillStyle="#f3e5dc";rounded(ctx,150,330,140,64,18);ctx.fill();
   ctx.fillStyle="#a37d69";ctx.fillRect(110,505,390,18);
   ctx.fillStyle="#927da6";ctx.fillRect(925,190,210,315);
   ctx.fillStyle="#b7d8e6";ctx.fillRect(945,210,170,135);
   ctx.fillStyle="rgba(255,255,255,.5)";ctx.fillRect(953,218,48,118);
   ctx.fillStyle="#9a7857";ctx.fillRect(1020,350,16,155);
  }
 }
 // Subtle foreground vignette and floor shading
 const vignette=ctx.createRadialGradient(640,350,230,640,350,850);vignette.addColorStop(0,"rgba(12,30,45,0)");vignette.addColorStop(1,"rgba(12,30,45,.16)");ctx.fillStyle=vignette;ctx.fillRect(0,0,W,H);
}
function drawCharacter(x,groundY,colour,name,action,t,phase){
 const skinTone=phase?"#c98765":"#e8b18c",hairTone=phase?"#302a3e":"#49342c";
 const bob=action==="jump"?Math.abs(Math.sin(t*5+phase))*.48:action==="celebrate"?Math.abs(Math.sin(t*5+phase))*.16:Math.sin(t*2.6+phase)*.025;
 const px=x+(action==="walk"?Math.sin(t*2.1+phase)*30:0),base=groundY-bob*60;
 const walk=Math.sin(t*7.2+phase),armWave=Math.sin(t*7+phase);
 // Soft contact shadow and floor glow
 const shadow=ctx.createRadialGradient(px,groundY-3,8,px,groundY-3,92);shadow.addColorStop(0,"rgba(24,41,48,.30)");shadow.addColorStop(1,"rgba(24,41,48,0)");
 ctx.fillStyle=shadow;ctx.beginPath();ctx.ellipse(px,groundY-3,100,22,0,0,Math.PI*2);ctx.fill();
 // Legs with denim shading and moving knees
 const legL=action==="walk"?walk*22:action==="sit"?-8:0,legR=-legL;
 const jeans=makeGradient(px-35,base-112,px+35,base-4,[[0,"#536b89"],[.42,"#344d6d"],[1,"#273a56"]]);
 strokePath([[px-19,base-105],[px-22+legL*.55,base-54],[px-26+legL,base-13]],23,jeans);
 strokePath([[px+19,base-105],[px+22+legR*.55,base-54],[px+26+legR,base-13]],23,jeans);
 strokePath([[px-28+legL,base-35],[px-25+legL,base-17]],3,"rgba(220,232,246,.25)");
 strokePath([[px+24+legR,base-35],[px+27+legR,base-17]],3,"rgba(220,232,246,.25)");
 // Shoes with highlight and sole
 const shoe=(sx)=>{ellipse(sx,base-5,25,12,"#202e43");ellipse(sx-2,base-11,24,10,"#425b76");strokePath([[sx-10,base-13],[sx+7,base-13]],2,"#d8e5ee")};
 shoe(px-26+legL);shoe(px+27+legR);
 // Neck and body
 const shirt=makeGradient(px-55,base-245,px+55,base-90,[[0,"#ffffff"],[.18,colour],[.66,colour],[1,"#36506a"]]);
 ctx.fillStyle=skinTone;rounded(ctx,px-14,base-236,28,35,9);ctx.fill();
 ctx.fillStyle=shirt;ctx.beginPath();ctx.moveTo(px-37,base-225);ctx.quadraticCurveTo(px,base-244,px+37,base-225);ctx.lineTo(px+53,base-109);ctx.quadraticCurveTo(px,base-88,px-53,base-109);ctx.closePath();ctx.fill();
 // Collar, seams and pocket
 ctx.fillStyle="rgba(255,255,255,.72)";ctx.beginPath();ctx.moveTo(px-16,base-225);ctx.lineTo(px,base-205);ctx.lineTo(px+17,base-225);ctx.lineTo(px+7,base-195);ctx.lineTo(px,base-190);ctx.lineTo(px-8,base-195);ctx.closePath();ctx.fill();
 strokePath([[px-32,base-119],[px+31,base-119]],2,"rgba(255,255,255,.25)");
 ctx.fillStyle="rgba(255,255,255,.18)";rounded(ctx,px+13,base-166,22,26,4);ctx.fill();
 // Arms use two articulated segments with skin hands
 let leftAngle=action==="wave"?-2.45:action==="celebrate"||action==="jump"?-2.5:action==="comfort"?-.8:action==="point"?-1.8:action==="walk"?-.45+walk*.35:-.18;
 let rightAngle=action==="wave"?2.45+armWave*.16:action==="celebrate"||action==="jump"?2.5:action==="comfort"?1.15:action==="point"?1.75:action==="walk"?.45-walk*.35:.18;
 const arm=(side,angle)=>{
  const sx=px+side*41,sy=base-211;
  const ex=sx+Math.sin(angle)*40,ey=sy+Math.cos(angle)*40;
  const hx=sx+Math.sin(angle)*77,hy=sy+Math.cos(angle)*77;
  const armShade=makeGradient(sx-12,sy,sx+18,hy,[[0,"#f2c6a6"],[.4,colour],[1,"#36516f"]]);
  strokePath([[sx,sy],[ex,ey],[hx,hy]],20,armShade);
  ellipse(ex,ey,11,11,skinTone);ellipse(hx,hy,11,12,skinTone);
  ellipse(hx-3,hy-4,4,3,"rgba(255,255,255,.3)");
 };
 arm(-1,leftAngle);arm(1,rightAngle);
 // Head: shaded cheeks, jaw and ears
 const headY=base-292;
 const face=makeGradient(px-65,headY-55,px+66,headY+65,[[0,"#ffe0bd"],[.48,skinTone],[1,"#b9795c"]]);
 ellipse(px,headY,65,73,face);
 ellipse(px-62,headY+5,11,17,skinTone);ellipse(px+62,headY+5,11,17,skinTone);
 // Hair cap and side locks
 const hair=makeGradient(px-60,headY-65,px+52,headY+8,[[0,"#725344"],[.42,hairTone],[1,"#211e2b"]]);
 ctx.fillStyle=hair;ctx.beginPath();ctx.moveTo(px-62,headY-4);ctx.quadraticCurveTo(px-73,headY-82,px-5,headY-78);ctx.quadraticCurveTo(px+65,headY-82,px+63,headY-5);ctx.quadraticCurveTo(px+33,headY-22,px+19,headY-48);ctx.quadraticCurveTo(px-7,headY-18,px-28,headY-36);ctx.quadraticCurveTo(px-41,headY-13,px-62,headY-4);ctx.fill();
 ellipse(px-48,headY+13,13,31,hairTone);ellipse(px+49,headY+10,13,28,hairTone);
 // Eyebrows, eyes, pupils and tiny catchlights
 strokePath([[px-30,headY-15],[px-13,headY-19]],4,hairTone);
 strokePath([[px+12,headY-19],[px+30,headY-15]],4,hairTone);
 ellipse(px-22,headY+1,10,13,"#fffdf8");ellipse(px+22,headY+1,10,13,"#fffdf8");
 ellipse(px-20,headY+3,5,8,"#344b68");ellipse(px+24,headY+3,5,8,"#344b68");
 ellipse(px-22,headY,2.2,3,"#fff");ellipse(px+22,headY,2.2,3,"#fff");
 ellipse(px-38,headY+28,10,5,"rgba(238,130,123,.22)");ellipse(px+38,headY+28,10,5,"rgba(238,130,123,.22)");
 // Nose and smile
 strokePath([[px,headY+9],[px-3,headY+19],[px+3,headY+21]],2,"rgba(139,83,68,.6)");
 ctx.strokeStyle="#914e4b";ctx.lineWidth=3.2;ctx.beginPath();ctx.arc(px,headY+29,15,.2,Math.PI-.2);ctx.stroke();
 // Soft highlight on cheek and top of head
 ellipse(px-20,headY-28,18,8,"rgba(255,255,255,.17)");
 // Small name label sits below shoes, away from captions
 ctx.fillStyle="rgba(18,32,52,.72)";rounded(ctx,px-60,base+8,120,25,12);ctx.fill();
 ctx.fillStyle="#fff";ctx.font="bold 15px Arial";ctx.textAlign="center";ctx.fillText(name,px,base+26);ctx.textAlign="left";
}
function stopVoice(){if(currentVoice){try{currentVoice.stop()}catch(e){}currentVoice=null}}
function playVoice(index){
 if(!decodedClips.length||!audioContext)return;
 stopVoice();
 const clip=decodedClips[index];if(!clip)return;
 const source=audioContext.createBufferSource(),gain=audioContext.createGain();
 source.buffer=clip;gain.gain.value=.92;source.connect(gain);
 gain.connect(audioContext.destination);
 if(audioDestination)gain.connect(audioDestination);
 source.onended=()=>{if(currentVoice===source)currentVoice=null};
 source.start(0);currentVoice=source;
}
async function prepareNarration(){
 if(!AUDIO_CLIPS.length)return;
 if(!audioContext){audioContext=new (window.AudioContext||window.webkitAudioContext)();audioDestination=audioContext.createMediaStreamDestination()}
 const resumePromise=audioContext.resume();
 if(decodedClips.length!==AUDIO_CLIPS.length){
  decodedClips=[];
  for(const encoded of AUDIO_CLIPS){
   const binary=atob(encoded),bytes=new Uint8Array(binary.length);
   for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);
   const buffer=await audioContext.decodeAudioData(bytes.buffer.slice(0));
   decodedClips.push(buffer);
  }
 }
 await resumePromise;
}
function drawScene(elapsed){
 const safe=Math.min(elapsed,STORY.duration-.001),index=Math.min(STORY.scenes.length-1,Math.floor(safe/SCENE)),local=safe-index*SCENE;
 const scene=STORY.scenes[index];
 if(index!==active){active=index;status.textContent=scene.heading+" — "+scene.action_text;playVoice(index)}
 background(scene.setting,local);
 drawCharacter(440,532,STORY.colours[0],STORY.names[0],scene.action_a,local,0);
 drawCharacter(840,532,STORY.colours[1],STORY.names[1],scene.action_b,local,1.4);
 // Cinematic title plate
 ctx.fillStyle="rgba(12,27,47,.76)";rounded(ctx,42,31,850,75,18);ctx.fill();
 ctx.fillStyle="#a8f5df";ctx.font="bold 16px Arial";ctx.fillText(STORY.theme.toUpperCase()+"  ·  AURELORA VIDEO MAKER",66,57);
 ctx.fillStyle="#fff";ctx.font="bold 29px Georgia";ctx.fillText(STORY.title.slice(0,54),66,91);
 // Caption plate and progress line
 ctx.fillStyle="rgba(12,27,47,.88)";rounded(ctx,42,582,1196,98,20);ctx.fill();
 ctx.fillStyle="#a8f5df";ctx.font="bold 16px Arial";ctx.fillText("SCENE "+(index+1)+" / "+STORY.scenes.length,68,610);
 ctx.fillStyle="#fff";ctx.font="bold 27px Georgia";ctx.fillText(scene.heading,68,646);
 ctx.fillStyle="#e1eaf7";ctx.font="19px Arial";ctx.fillText(scene.caption,68,671);
 ctx.fillStyle="rgba(255,255,255,.35)";ctx.fillRect(52,704,1176,5);ctx.fillStyle="#a7f2df";ctx.fillRect(52,704,1176*Math.min(1,safe/STORY.duration),5);
}
function setButtons(activeState){previewBtn.disabled=activeState;recordBtn.disabled=activeState;stopBtn.disabled=!activeState}
function tick(now){
 if(!playing)return;
 const elapsed=(now-start)/1000;
 if(elapsed>=STORY.duration){drawScene(STORY.duration-.001);playing=false;if(recording&&recorder&&recorder.state!=="inactive")recorder.stop();else setButtons(false);return}
 drawScene(elapsed);frame=requestAnimationFrame(tick);
}
async function begin(makeRecording){
 if(playing)return;
 try{
  await prepareNarration();
 }catch(error){
  status.textContent="Narration audio could not be loaded. Please regenerate the voice track and try again.";
  setButtons(false);return;
 }
 if(objectUrl){URL.revokeObjectURL(objectUrl);objectUrl=null}
 stopVoice();download.style.display="none";video.style.display="none";active=-1;playing=true;recording=makeRecording;start=performance.now();setButtons(true);
 if(makeRecording){
  if(!window.MediaRecorder||!canvas.captureStream){playing=false;recording=false;setButtons(false);status.textContent="This browser does not support video recording. Please try Chrome or Edge.";return}
  // Paint the opening frame before capture, but wait to start narration until
  // the recorder is already running so the first spoken word is not clipped.
  active=0;drawScene(0);
  const canvasStream=canvas.captureStream(30),tracks=canvasStream.getVideoTracks();
  if(audioDestination)audioDestination.stream.getAudioTracks().forEach(track=>tracks.push(track));
  const stream=new MediaStream(tracks);
  const mimeTypes=["video/webm;codecs=vp9,opus","video/webm;codecs=vp8,opus","video/webm"];
  const mime=mimeTypes.find(type=>MediaRecorder.isTypeSupported(type))||"";
  try{recorder=mime?new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:5200000}):new MediaRecorder(stream)}catch(err){recorder=new MediaRecorder(stream)}
  chunks=[];recorder.ondataavailable=e=>{if(e.data&&e.data.size)chunks.push(e.data)};
  recorder.onstop=()=>{
   stopVoice();recording=false;setButtons(false);
   const type=recorder.mimeType||"video/webm",blob=new Blob(chunks,{type});
   objectUrl=URL.createObjectURL(blob);download.href=objectUrl;
   download.download="aurelora-"+STORY.theme.toLowerCase().replace(/[^a-z0-9]+/g,"-")+".webm";
   download.textContent="⬇ Download your video with audio (WEBM)";download.style.display="block";
   video.src=objectUrl;video.style.display="block";
   status.textContent=AUDIO_CLIPS.length?"Your video with spoken narration is ready. Download it below.":"Your video is ready. Download it below.";
  };
  recorder.start(250);
  active=-1;drawScene(0);
  status.textContent=AUDIO_CLIPS.length?"Recording picture and narration audio together… keep this tab open.":"Recording your video… keep this tab open.";
 }else{
  drawScene(0);
  status.textContent=AUDIO_CLIPS.length?"Preview playing with narration…":"Preview playing…";
 }
 frame=requestAnimationFrame(tick);
}
previewBtn.addEventListener("click",()=>begin(false));
recordBtn.addEventListener("click",()=>begin(true));
stopBtn.addEventListener("click",()=>{playing=false;cancelAnimationFrame(frame);stopVoice();if(recording&&recorder&&recorder.state!=="inactive")recorder.stop();else setButtons(false)});
drawScene(0);
})();
</script>
</body>
</html>"""
    return page.replace("__STORY__", safe_data).replace("__AUDIO__", safe_audio).replace("__DURATION__", str(story["duration"]))


def _render_legacy_2_5d_video_maker() -> None:
    """Show Aurelora's richer no-video-credit cartoon maker with optional recorded narration."""
    st.markdown("# 🎬 Aurelora Video Maker")
    st.write("Create short storybook-style cartoon videos with more detailed characters, layered scenes and optional spoken narration.")
    st.caption("The animation runs in each visitor's browser. Voice narration is generated online and mixed into the downloadable video. No paid video-generation API or per-video video credits are used.")

    with st.form("aurelora_video_maker_form"):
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
        create = st.form_submit_button("✨ Build my video", type="primary", use_container_width=True)

    if create:
        story = _build_story(topic, theme, first_name, second_name, int(duration))
        st.session_state["aurelora_video_story"] = story
        st.session_state.pop("aurelora_video_audio", None)
        st.session_state.pop("aurelora_video_audio_signature", None)
        st.success("Your video storyboard is ready. Choose a narrator, generate the voice track, then preview and export.")

    story = st.session_state.get("aurelora_video_story")
    if not story:
        st.markdown("### Create your cartoon")
        st.write("Choose a theme, give your characters names and build a short animated story. Add spoken narration to the video before exporting.")
        st.info("This is a stylised 2.5D storybook animation rather than photorealistic AI footage. The voiceover is optional.")
        return

    st.divider()
    st.subheader("1. Add spoken narration")
    voice_label = st.selectbox("Narrator voice", list(VOICE_OPTIONS.keys()), index=0, key="aurelora_video_voice")
    voice = VOICE_OPTIONS[voice_label]
    include_audio = st.checkbox("Include spoken narration in my downloaded video", value=True, key="aurelora_video_audio_enabled")
    signature = _story_signature(story, voice)
    audio_state = st.session_state.get("aurelora_video_audio")
    audio_ready = bool(
        include_audio
        and isinstance(audio_state, list)
        and st.session_state.get("aurelora_video_audio_signature") == signature
        and len(audio_state) == len(story["scenes"])
    )

    if include_audio:
        if audio_ready:
            st.success(f"Voice narration is ready for all {len(audio_state)} scenes. It will be included in the video recording.")
        else:
            st.caption("Generate a spoken line for every scene. The audio will play during preview and be mixed into the downloaded WebM.")
            if st.button("🔊 Generate voice narration", type="primary", use_container_width=True):
                try:
                    with st.spinner("Creating the spoken narration for each scene…"):
                        clips = _generate_narration(story, voice)
                    st.session_state["aurelora_video_audio"] = clips
                    st.session_state["aurelora_video_audio_signature"] = signature
                    st.success("Narration generated successfully. The video will include this audio track.")
                    st.rerun()
                except Exception as exc:
                    st.error("The voice service could not create the narration. Check your internet connection and try again. Details: " + str(exc)[:260])
    else:
        st.info("Narration is switched off. The exported video will be silent.")

    st.divider()
    st.subheader("2. Preview and export")
    st.caption("Press Preview to watch and hear the narration. Press Create video to record the picture and audio together.")
    narration_clips = audio_state if audio_ready else []
    st.iframe(_render_html(story, narration_clips), height=720, alt="Aurelora Video Maker animation preview and video recorder")
    st.caption("Export format: WebM with Opus audio when narration is enabled. Narration text is sent to Microsoft's online speech service to create the voice track; do not include private or identifying information in story names or text.")


def render_video_maker() -> None:
    """Agnes AI video generation, with the existing 2.5D creator retained as fallback."""
    import os
    import time
    import urllib.error
    import urllib.parse
    import urllib.request

    st.markdown("# 🎬 Aurelora AI Video Studio")
    st.write("Create real AI-generated video clips from a text prompt, then preview and download the MP4.")
    st.caption("Powered by Agnes AI. Video generation is asynchronous and uses your Agnes account quota.")

    api_key = ""
    try:
        api_key = str(st.secrets.get("AGNES_API_KEY", "")).strip()
    except Exception:
        pass
    api_key = api_key or os.environ.get("AGNES_API_KEY", "").strip()

    if not api_key:
        st.warning("Agnes AI is not connected yet. Add AGNES_API_KEY in Streamlit Cloud → Manage app → Settings → Secrets, then restart the app.")
        st.code('AGNES_API_KEY = "paste_your_new_agnes_key_here"', language="toml")
    else:
        st.success("Agnes AI API key detected securely.")
        with st.form("aurelora_agnes_video_form"):
            prompt = st.text_area(
                "Describe the video you want",
                placeholder="A cinematic 3D story about two friends helping a new student feel welcome, expressive characters, natural movement, warm lighting...",
                height=130,
                max_chars=2000,
            )
            left, right = st.columns(2)
            with left:
                model_label = st.selectbox(
                    "Video quality",
                    ["Fast · 720p", "Higher quality · up to 2K"],
                    index=0,
                )
                seconds = st.selectbox("Duration", [5, 8, 10, 12], index=0)
            with right:
                aspect = st.selectbox("Video format", ["16:9", "9:16", "1:1"], index=0)
                st.caption("Generation time and credit use depend on model, duration and account plan.")
            generate = st.form_submit_button("✨ Generate AI video", type="primary", use_container_width=True)

        if generate:
            if not prompt.strip():
                st.error("Please enter a video description first.")
            else:
                model = "agnes-video-2.5-flash" if model_label == "Fast · 720p" else "agnes-video-2.5"
                payload = {
                    "model": model,
                    "prompt": prompt.strip(),
                    "seconds": int(seconds),
                    "size": "720P" if model.endswith("flash") else "1080P",
                    "aspect_ratio": aspect,
                }
                headers = {
                    "Authorization": "Bearer " + api_key,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                }

                def agnes_request(url: str, data: dict | None = None) -> dict:
                    body = json.dumps(data).encode("utf-8") if data is not None else None
                    req = urllib.request.Request(url, data=body, headers=headers, method="POST" if body is not None else "GET")
                    try:
                        with urllib.request.urlopen(req, timeout=90) as response:
                            raw = response.read().decode("utf-8", errors="replace")
                    except urllib.error.HTTPError as exc:
                        detail = exc.read().decode("utf-8", errors="replace")
                        raise RuntimeError(f"Agnes AI returned HTTP {exc.code}: {detail[:500]}") from exc
                    except urllib.error.URLError as exc:
                        raise RuntimeError(f"Could not connect to Agnes AI: {exc.reason}") from exc
                    try:
                        return json.loads(raw)
                    except json.JSONDecodeError as exc:
                        raise RuntimeError("Agnes AI returned an unreadable response.") from exc

                try:
                    with st.spinner("Submitting your video request to Agnes AI…"):
                        created = agnes_request("https://apihub.agnes-ai.com/v1/videos", payload)
                    video_id = created.get("video_id") or created.get("id")
                    if not video_id:
                        raise RuntimeError("Agnes AI did not return a video_id. Response: " + json.dumps(created)[:500])

                    st.info("Video request accepted. Waiting for Agnes AI to finish rendering…")
                    progress = st.progress(0)
                    status_box = st.empty()
                    result = created
                    poll_url = (
                        "https://apihub.agnes-ai.com/agnesapi?"
                        + urllib.parse.urlencode({"video_id": video_id, "model_name": model})
                    )
                    for attempt in range(120):
                        status = str(result.get("status", "")).lower()
                        pct = int(result.get("progress") or 0)
                        progress.progress(max(0, min(100, pct)))
                        status_box.caption(f"Agnes AI status: {status or 'processing'} · {pct}%")
                        if status in ("completed", "succeeded", "success"):
                            break
                        if status in ("failed", "error", "cancelled"):
                            raise RuntimeError(str(result.get("error") or "Agnes AI video generation failed."))
                        time.sleep(5)
                        result = agnes_request(poll_url)
                    else:
                        raise RuntimeError("Video generation is taking longer than expected. Your request may still be processing; try again later.")

                    video_url = result.get("url") or result.get("video_url")
                    if not video_url:
                        raise RuntimeError("Agnes AI marked the job complete but did not return a video URL.")
                    st.session_state["aurelora_agnes_video_url"] = video_url
                    st.session_state["aurelora_agnes_video_prompt"] = prompt.strip()
                    st.success("Your AI-generated video is ready!")
                except Exception as exc:
                    st.error("Video generation could not be completed: " + str(exc)[:700])

        saved_url = st.session_state.get("aurelora_agnes_video_url")
        if saved_url:
            st.subheader("Your generated video")
            st.video(saved_url)
            st.link_button("Open / download MP4", saved_url, use_container_width=True)

    with st.expander("Use the original 2.5D storybook creator instead"):
        st.caption("The original browser-rendered Aurelora storybook animation and narration tool is preserved as a fallback.")
        _render_legacy_2_5d_video_maker()
