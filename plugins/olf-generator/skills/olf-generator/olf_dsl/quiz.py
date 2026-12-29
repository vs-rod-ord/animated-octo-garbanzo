"""`quiz` page key: simple YAML questions -> self-contained quiz index.html plus
the manifest.json / config that make Android's 'Start Question(s)' button work
(category Activity_HTML_QUIZ). See DSL_SPEC.md 4.6e."""
import json
import uuid

QUIZ_KEYS = {"title", "questions", "at", "width", "height", "shuffle",
             "time_limit", "theme", "poster"}
Q_KEYS = {"q", "type", "options", "answer", "explanation", "image"}
TYPES = {"single": "SINGLE_SELECT", "true_false": "TRUE_FALSE",
         "short": "SHORT_ANSWER"}


def infer_type(q):
    if q.get("type"):
        return q["type"]
    if q.get("options"):
        return "single"
    if isinstance(q.get("answer"), bool):
        return "true_false"
    return "short"


def check(body, where, errors):
    if not isinstance(body, dict):
        errors.append(f"{where}: must be a mapping")
        return
    for k in body:
        if k not in QUIZ_KEYS:
            errors.append(f"{where}: unknown key {k!r} (valid: {sorted(QUIZ_KEYS)})")
    qs = body.get("questions")
    if not isinstance(qs, list) or not qs:
        errors.append(f"{where}: 'questions' must be a non-empty list")
        return
    for i, q in enumerate(qs, 1):
        w = f"{where} question {i}"
        if not isinstance(q, dict) or not q.get("q"):
            errors.append(f"{w}: needs a 'q' (question text)")
            continue
        for k in q:
            if k not in Q_KEYS:
                errors.append(f"{w}: unknown key {k!r} (valid: {sorted(Q_KEYS)})")
        t = infer_type(q)
        if t not in TYPES:
            errors.append(f"{w}: type must be one of {sorted(TYPES)}")
            continue
        if "answer" not in q:
            errors.append(f"{w}: needs an 'answer'")
            continue
        if t == "single":
            opts = q.get("options")
            if not isinstance(opts, list) or not 2 <= len(opts) <= 8:
                errors.append(f"{w}: single needs 2-8 'options'")
            elif _answer_index(q) is None:
                errors.append(f"{w}: 'answer' must be an option text, a letter "
                              f"(A, B...) or a 1-based number")
        elif t == "true_false" and not isinstance(q["answer"], bool):
            errors.append(f"{w}: true_false 'answer' must be true or false")


def _answer_index(q):
    opts = [str(o) for o in q["options"]]
    a = q["answer"]
    if isinstance(a, int) and not isinstance(a, bool):
        return a - 1 if 1 <= a <= len(opts) else None
    a = str(a)
    if a in opts:
        return opts.index(a)
    if len(a) == 1 and a.upper().isalpha():
        i = ord(a.upper()) - 65
        return i if i < len(opts) else None
    return None


def normalize(body):
    """-> list of dicts {id, seq, type, content, options[], correct(idx|None),
    answers[], explanation, image}"""
    out = []
    for i, q in enumerate(body["questions"], 1):
        t = infer_type(q)
        n = {"id": str(uuid.uuid4()), "seq": i, "type": t,
             "content": str(q["q"]), "explanation": str(q.get("explanation", "")),
             "image": q.get("image")}
        if t == "single":
            n["options"] = [str(o) for o in q["options"]]
            n["correct"] = _answer_index(q)
        elif t == "true_false":
            n["options"] = ["True", "False"]
            n["correct"] = 0 if q["answer"] else 1
        else:
            a = q["answer"]
            n["answers"] = [str(x) for x in (a if isinstance(a, list) else [a])]
            n["options"] = []
            n["correct"] = None
        out.append(n)
    return out


def manifest(body, qs):
    quizzes = []
    for n in qs:
        opts = [{"content": o, "option_id": k + 1, "is_answer": k == n["correct"],
                 "is_ai_answer": False} for k, o in enumerate(n["options"])]
        quizzes.append({
            "id": n["id"], "seq": n["seq"], "content": n["content"],
            "quiz_type": TYPES[n["type"]], "option_type": "ALPHABET",
            "option_list": opts,
            "short_answer": n["answers"][0] if n["type"] == "short" else None,
            "img_url": None, "standards": []})
    return {"title": str(body.get("title", "Quiz")), "quizzes": quizzes}


def config(body, qs):
    return {"total-items": len(qs), "shuffle": bool(body.get("shuffle", False)),
            "time-limit": int(body.get("time_limit", 0))}


THEMES = {
    "light": ("#f8fafc", "#0f172a", "#ffffff", "#4f46e5", "#e2e8f0"),
    "dark": ("#0f172a", "#e2e8f0", "#1e293b", "#818cf8", "#334155"),
}


def html(body, qs):
    bg, fg, card, accent, line = THEMES.get(body.get("theme", "light"), THEMES["light"])
    data = [{"t": n["type"], "q": n["content"], "o": n["options"],
             "c": n["correct"], "a": n.get("answers"), "e": n["explanation"]}
            for n in qs]
    payload = json.dumps({"title": str(body.get("title", "Quiz")),
                          "shuffle": bool(body.get("shuffle", False)),
                          "limit": int(body.get("time_limit", 0)),
                          "qs": data}, ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.replace("__DATA__", payload).replace("__BG__", bg) \
        .replace("__FG__", fg).replace("__CARD__", card) \
        .replace("__ACC__", accent).replace("__LINE__", line)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Quiz</title><style>
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:__BG__;color:__FG__;font-family:system-ui,"Segoe UI",Arial,sans-serif}
#app{height:100%;display:flex;flex-direction:column;padding:2.2vh 3vw}
#top{display:flex;justify-content:space-between;font-size:max(14px,2.4vh);opacity:.75}
#bar{height:6px;background:__LINE__;border-radius:3px;margin:1vh 0 2vh}
#bar i{display:block;height:100%;width:0;background:__ACC__;border-radius:3px;transition:width .3s}
#q{font-size:max(22px,4.4vh);font-weight:700;line-height:1.25;margin-bottom:2vh}
#opts{display:flex;flex-direction:column;gap:1.2vh;flex:1;overflow:auto}
.o{display:flex;align-items:center;gap:14px;text-align:left;font:inherit;font-size:max(18px,3.2vh);
 background:__CARD__;color:__FG__;border:2px solid __LINE__;border-radius:12px;padding:1.4vh 18px;cursor:pointer}
.o b{flex:none;width:2.2em;height:2.2em;border-radius:50%;background:__ACC__;color:#fff;display:flex;align-items:center;justify-content:center;font-size:.8em}
.o:hover:not([disabled]){border-color:__ACC__}
.o.ok{border-color:#16a34a;background:#16a34a22}.o.bad{border-color:#dc2626;background:#dc262622}
#sa{display:flex;gap:10px}#sa input{flex:1;font:inherit;font-size:max(18px,3.2vh);padding:1.2vh 14px;border-radius:12px;border:2px solid __LINE__;background:__CARD__;color:__FG__}
.btn{font:inherit;font-size:max(18px,3vh);border:0;border-radius:12px;background:__ACC__;color:#fff;padding:1.2vh 26px;cursor:pointer}
#fb{min-height:7vh;font-size:max(16px,2.8vh);margin-top:1.4vh}
#fb .r{font-weight:700}#fb .ok{color:#16a34a}#fb .bad{color:#dc2626}
#foot{display:flex;justify-content:flex-end;margin-top:1vh}
#end{text-align:center;margin:auto;font-size:max(22px,4.6vh)}#end big{display:block;font-size:2.4em;font-weight:800;color:__ACC__}
</style></head><body><div id="app">
<div id="top"><span id="ttl"></span><span><span id="tm"></span> <span id="cnt"></span></span></div>
<div id="bar"><i></i></div>
<div id="main"><div id="q"></div><div id="opts"></div><div id="fb"></div>
<div id="foot"><button class="btn" id="nx" style="display:none">Next</button></div></div>
</div><script>
var D=__DATA__,L="ABCDEFGH",qs=D.qs.slice(),i=0,score=0,done=false,left=D.limit*60,timer=null;
if(D.shuffle)qs.sort(function(){return Math.random()-.5});
function $(id){return document.getElementById(id)}
$("ttl").textContent=D.title;
function norm(s){return String(s).trim().toLowerCase().replace(/\s+/g," ")}
function tick(){left--;if(left<=0){finish();return}
 $("tm").textContent=Math.floor(left/60)+":"+("0"+left%60).slice(-2)+"  \u00b7"}
function show(){
 var q=qs[i];done=false;
 $("cnt").textContent=(i+1)+" / "+qs.length;
 $("bar").firstChild.style.width=(i/qs.length*100)+"%";
 $("q").textContent=q.q;$("fb").innerHTML="";$("nx").style.display="none";
 $("nx").textContent=i==qs.length-1?"Finish":"Next";
 var box=$("opts");box.innerHTML="";
 if(q.t=="short"){
  box.innerHTML='<div id="sa"><input id="in" placeholder="Type your answer"><button class="btn" id="ck">Check</button></div>';
  $("ck").onclick=function(){grade(q,$("in").value)};
  $("in").onkeydown=function(e){if(e.key=="Enter")grade(q,$("in").value)};
 }else q.o.forEach(function(t,k){
  var b=document.createElement("button");b.className="o";b.id="o"+k;
  b.innerHTML="<b>"+(q.t=="true_false"?(k?"\u2717":"\u2713"):L[k])+"</b>";
  var s=document.createElement("span");s.textContent=t;b.appendChild(s);
  b.onclick=function(){grade(q,k)};box.appendChild(b)});
}
function grade(q,v){
 if(done)return;var ok;
 if(q.t=="short"){if(!String(v).trim())return;
  ok=q.a.some(function(a){return norm(a)==norm(v)});
  $("in").disabled=true;$("ck").style.display="none";
 }else{ok=v==q.c;
  q.o.forEach(function(_,k){var b=$("o"+k);b.disabled=true;
   if(k==q.c)b.classList.add("ok");else if(k==v)b.classList.add("bad")})}
 done=true;if(ok)score++;
 var m=ok?'<span class="r ok">Correct!</span>':'<span class="r bad">Not quite.</span>';
 if(!ok&&q.t=="short")m+=" Answer: "+q.a[0].replace(/</g,"&lt;");
 $("fb").innerHTML=m;
 if(q.e){var d=document.createElement("div");d.textContent=q.e;d.style.opacity=".8";$("fb").appendChild(d)}
 $("nx").style.display="";
}
function finish(){clearInterval(timer);
 $("app").innerHTML='<div id="end">'+D.title+'<big>'+score+' / '+qs.length+'</big><button class="btn" onclick="location.reload()">Try again</button></div>'}
$("nx").onclick=function(){if(++i>=qs.length)finish();else show()};
if(left>0)timer=setInterval(tick,1000);
show();
</script></body></html>
"""
