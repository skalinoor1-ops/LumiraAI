# LumiraAI_ProUI.py
from flask import Flask, render_template_string, request, jsonify
import requests, json, os

app = Flask(__name__)
app.secret_key = "super_secret_key"

# ---------------- CONFIG ----------------
OPENROUTER_API_KEY = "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"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "gpt-3.5-turbo"
MEMORY_FILE = "memory.json"

# ---------------- MEMORY ----------------
def load_memory():
    system_prompt = (
        "You are Lumira AI, a smart AI assistant like ChatGPT. "
        "Always answer friendly, with emojis, and wrap code in triple backticks ``` for scripts."
    )
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                memory = json.load(f)
                if memory and memory[0]["role"] == "system":
                    return memory
        except:
            pass
    return [{"role":"system","content":system_prompt}]

def save_memory(memory):
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(memory, f, indent=2)
    except:
        pass

chat_memory = load_memory()

# ---------------- OPENROUTER REQUEST ----------------
def openrouter_generate(messages):
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": MODEL,
        "messages": messages,
        "temperature": 0.7
    }
    try:
        res = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=20)
        res.raise_for_status()
        data = res.json()
        reply = data["choices"][0]["message"]["content"]
        return True, reply.replace("\n","<br>")
    except requests.exceptions.HTTPError as e:
        return False, f"⚠️ API Error {res.status_code}: {res.text}"
    except Exception as e:
        return False, f"⚠️ Connection Error: {e}"

# ---------------- HTML UI ----------------
HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>⚡ Lumira AI ⚡</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700&display=swap');

body{
    margin:0;
    font-family:'Roboto',sans-serif;
    background:#0d0d1a;
    color:#e6f7ff;
    display:flex;
    justify-content:center;
    align-items:center;
    height:100vh;
    overflow:hidden;
}

.container{
    width:95%;
    max-width:950px;
    height:90vh;
    background:linear-gradient(135deg,#1a1a2e,#0a0c1f);
    border-radius:30px;
    padding:25px;
    display:flex;
    flex-direction:column;
    box-shadow:0 0 50px rgba(0,255,255,0.2);
    border:1px solid rgba(255,255,255,0.05);
}

.messages{
    flex:1;
    overflow:auto;
    padding:15px;
    border-radius:20px;
    display:flex;
    flex-direction:column;
    gap:14px;
    background:rgba(255,255,255,0.02);
}

.msg{
    padding:16px 22px;
    border-radius:20px;
    max-width:85%;
    word-wrap:break-word;
    position:relative;
    line-height:1.6;
    transition:all 0.3s ease;
}

.user{
    align-self:flex-end;
    background:linear-gradient(90deg,#0b63ff,#00b4ff);
    color:white;
    box-shadow:0 6px 18px rgba(0,0,0,0.25);
}

.ai{
    align-self:flex-start;
    background:linear-gradient(135deg,#23233b,#18202f);
    color:#e6f7ff;
    box-shadow:0 6px 18px rgba(0,0,0,0.25);
}

.input-row{
    display:flex;
    gap:12px;
    padding-top:12px;
}

input[type="text"]{
    flex:1;
    padding:18px;
    border-radius:15px;
    border:1px solid rgba(255,255,255,0.05);
    background:rgba(0,0,0,0.55);
    color:#e6f7ff;
    outline:none;
    font-size:18px;
}

button.send{
    padding:18px 28px;
    border-radius:15px;
    border:none;
    background:linear-gradient(90deg,#00f6ff,#ff6eff);
    color:#042;
    font-weight:700;
    cursor:pointer;
    font-size:18px;
    transition:all 0.3s ease;
}
button.send:hover{transform:scale(1.08);}

.typing{
    font-style:italic;
    color:#9fb;
    display:flex;
    gap:6px;
    align-items:center;
    margin-bottom:6px;
}

.dot{
    width:8px;
    height:8px;
    background:#9fb;
    border-radius:50%;
    animation:blink 1.2s infinite;
}
.dot:nth-child(2){animation-delay:0.2s;}
.dot:nth-child(3){animation-delay:0.4s;}
@keyframes blink{0%,80%,100%{opacity:0;}40%{opacity:1;}}

.code-box{
    background:#1c1c2f;
    border:1px solid rgba(255,255,255,0.05);
    padding:16px;
    border-radius:14px;
    font-family:monospace;
    white-space:pre-wrap;
    overflow:auto;
    margin-bottom:10px;
    width:100%;
    height:280px;
    font-size:15px;
    line-height:1.5;
    color:#e6f7ff;
}
</style>
</head>
<body>
<div class="container">
  <div class="messages" id="messages"></div>
  <div class="input-row">
    <input id="userInput" type="text" placeholder="Ask Lumira AI anything...">
    <button class="send" onclick="sendMessage()">Send</button>
  </div>
</div>
<script>
function appendMessage(role,text){
  const messages=document.getElementById('messages');
  const div=document.createElement('div'); 
  div.className='msg '+(role==='user'?'user':'ai');

  // Detect code blocks
  const codeRegex=/(`{3,})([\s\S]*?)\1/g;
  let lastIndex=0,match;
  while((match=codeRegex.exec(text))!==null){
    if(match.index>lastIndex){ 
        const span=document.createElement('div'); 
        span.innerHTML=text.slice(lastIndex,match.index); 
        div.appendChild(span);
    }
    const codeDiv=document.createElement('textarea'); 
    codeDiv.className='code-box'; 
    codeDiv.readOnly=true; 
    codeDiv.textContent=match[2]; 
    div.appendChild(codeDiv);
    lastIndex=match.index+match[0].length;
  }
  if(lastIndex<text.length){ 
      const span=document.createElement('div'); 
      span.innerHTML=text.slice(lastIndex); 
      div.appendChild(span);
  }
  
  messages.appendChild(div); 
  messages.scrollTop=messages.scrollHeight;
}

function sendMessage(){
  const input=document.getElementById('userInput'); 
  const text=input.value.trim();
  if(!text) return; 
  appendMessage('user',text); 
  input.value='';
  
  const typing=document.createElement('div'); 
  typing.className='msg ai typing'; 
  typing.innerHTML='Lumira is typing... 🤖<div class="dot"></div><div class="dot"></div><div class="dot"></div>'; 
  typing.id='typing'; 
  document.getElementById('messages').appendChild(typing);

  fetch('/ask',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({message:text})
  })
  .then(res=>res.json())
  .then(data=>{
      document.getElementById('typing').remove(); 
      appendMessage('ai',data.reply);
  })
  .catch(err=>{
      document.getElementById('typing').remove(); 
      appendMessage('ai','⚠️ Error connecting to API.');
  });
}

document.getElementById('userInput').addEventListener('keydown', function(e){
    if(e.key==='Enter'){sendMessage();}
});
</script>
</body>
</html>
"""

# ---------------- ROUTES ----------------
@app.route("/")
def index(): return render_template_string(HTML_TEMPLATE)

@app.route("/ask", methods=["POST"])
def ask():
    global chat_memory
    user_msg = request.json.get("message","").strip()
    if not user_msg: return jsonify({"reply":"⚠️ Empty message"}),400
    chat_memory.append({"role":"user","content":user_msg})
    success, reply = openrouter_generate(chat_memory)
    chat_memory.append({"role":"assistant","content":reply})
    save_memory(chat_memory)
    return jsonify({"reply":reply})

# ---------------- RUN ----------------
if __name__=="__main__":
    app.run(debug=True)
