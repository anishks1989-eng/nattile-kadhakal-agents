"""v2 comic format for the 11 Dec reels: 10 beats, ~45 s, cold open + FLASHBACK, pop words, sounds, end question."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def C(who, x, pose="stand", face="neutral", **kw):
    return dict(who=who, x=x, pose=pose, face=face, **kw)


def P(kind, **kw):
    return dict(kind=kind, **kw)


def POP(text, x=.72, y=.47, at=.25, col="yellow", sound="pop", size=118, **kw):
    return dict(text=text, x=x, y=y, at=at, col=col, sound=sound, size=size, **kw)


def LBL(text, x, y, at=0.2):
    return dict(text=text, x=x, y=y, at=at, style="label")


def B(bg, line, chars, props=(), pop=(), fx=(), cam="zoom_in", time="day", tag=None, sounds=(), speaker=None, **kw):
    d = dict(bg=bg, time=time, chars=list(chars), props=list(props), pop=list(pop), fx=list(fx), cam=cam,
             sounds=list(sounds), **kw)
    if tag:
        d["tag"] = tag
    if speaker:
        d["speaker"] = speaker
    return line, d


GIFT = dict(
    job="20261211-1900", hook="കല്യാണവീട്ടിൽ ഒരു ഷോക്ക്!",
    question="നിങ്ങളുടെ വീട്ടിലും ഗിഫ്റ്റ് പേപ്പർ മടക്കി സൂക്ഷിക്കാറുണ്ടോ? 🎁👇",
    cast={"kiran": {"type": "boy", "shirt": "#2ecc71", "lower": "#34495e"},
          "amma": {"type": "woman", "shirt": "#f1c40f", "lower": "saree"},
          "achan": {"type": "man", "shirt": "#2c3e7a", "lower": "mundu"},
          "cousin": {"type": "girl", "shirt": "#e84393"}},
    beats=[
        B("hall", "കല്യാണവീട്ടിൽ കസിൻ ഗിഫ്റ്റ് തുറന്നു… അതിനുള്ളിൽ എന്റെ പേരുള്ള പഴയ ബർത്ത്ഡേ കാർഡ്!",
          [C("kiran", .25, "shock", "shock", anim="tremble"), C("cousin", .75, "hold", "shock", look="left", talk=False)],
          [P("wrapper", hold="cousin", s=.6, at=.45), P("card", x=.5, y=.42, s=.8, anim="float")],
          [POP("?!", x=.25, y=.48, at=.3, col="red", sound="scratch")], cam="punch"),
        B("living_room", "എല്ലാം തുടങ്ങിയത് രണ്ടു മാസം മുമ്പ്, എന്റെ പിറന്നാളിന്.",
          [C("kiran", .45, "hold", "happy", anim="bounce")], [P("gift", hold="kiran", s=.7, at=.45)],
          fx=["sparkle:kiran"], tag="FLASHBACK", sounds=["slide_down@0.0"]),
        B("living_room", "ഗിഫ്റ്റ് കയ്യിൽ കിട്ടിയതും ഞാൻ പേപ്പർ കീറാൻ തുടങ്ങി. അപ്പോൾ പുറകിൽ നിന്ന് ഒരു അലർച്ച!",
          [C("kiran", .3, "hold", "shock", flip=True), C("amma", .9, "shock", "shock", look="left", to_x=.68, anim="squash")],
          [P("gift", hold="kiran", s=.7, at=.45)], [POP("നിർത്ത്!!", x=.7, y=.47, at=1.6, col="red", sound="boing")], cam="punch"),
        B("living_room", "\"കീറരുത്! ആ പേപ്പർ ഇനിയും ഉപയോഗിക്കാനുള്ളതാ!\" അമ്മ ഓടി വന്ന് എന്റെ കൈ പിടിച്ചു.",
          [C("kiran", .32, "hold", "sad", flip=True), C("amma", .66, "point", "angry", look="left", pose2="shock")],
          [P("gift", hold="kiran", s=.7, at=.45)], fx=["sweat:kiran"], speaker="amma"),
        B("living_room", "പിന്നെ ഒരു ഓപ്പറേഷൻ ആയിരുന്നു. ടേപ്പ് ഓരോ മില്ലീമീറ്ററായി ഇളക്കി. തുറക്കാൻ എടുത്തത് അര മണിക്കൂർ!",
          [C("kiran", .36, "hold", "neutral", flip=True, anim="tremble"), C("amma", .72, "think", "neutral", look="left")],
          [P("wrapper", hold="kiran", s=.7, at=.45)], [POP("30 മിനിറ്റ്!", x=.5, y=.47, at=1.2, col="white", sound="tick")],
          fx=["sweat:kiran"]),
        B("bedroom", "അമ്മ ആ പേപ്പർ ഇസ്തിരിയിട്ട പോലെ മടക്കി അലമാരയിൽ വെച്ചു. അവിടെ ഇതുപോലെ വേറെ നൂറെണ്ണം!",
          [C("amma", .55, "hold", "happy", anim="nod")],
          [P("almirah", x=.16, y=.72, s=1.6), P("wrapper", hold="amma", s=.6, at=.5)],
          [POP("x100", x=.2, y=.48, at=1.8, col="yellow", sound="tada")], fx=["sparkle:amma"]),
        B("bedroom", "അച്ഛൻ അഭിമാനത്തോടെ പറഞ്ഞു, \"ഇതാണ് മോനേ മിഡിൽ ക്ലാസ് സേവിംഗ്സ് സ്കീം!\"",
          [C("achan", .5, "hips", "happy", pose2="point"), C("kiran", .18, "stand", "shock", flip=True, scale=.95)],
          [], [POP("ഹ ഹ!", x=.75, y=.47, at=2.2, col="yellow", sound="pop")], speaker="achan"),
        B("hall", "രണ്ടു മാസം കഴിഞ്ഞ് മാമന്റെ മകളുടെ കല്യാണം. അമ്മ സമ്മാനം പൊതിഞ്ഞത്, അതേ പേപ്പറിൽ!",
          [C("amma", .3, "hold", "sly", flip=True), C("cousin", .72, "wave", "happy", look="left", anim="wave", talk=False)],
          [P("gift", hold="amma", s=.65, at=.45)], [POP("അതേ പേപ്പർ!", x=.5, y=.47, at=2.4, col="red", sound="boing")],
          tag="2 മാസം കഴിഞ്ഞ്"),
        B("hall", "കസിൻ ഗിഫ്റ്റ് തുറന്നപ്പോൾ എല്ലാവരും കണ്ടു. ഉള്ളിൽ ഒട്ടിച്ചിരിക്കുന്നു, ഹാപ്പി ബർത്ത്ഡേ കിരൺ!",
          [C("cousin", .72, "hold", "shock", look="left", talk=False), C("kiran", .25, "shock", "shock", anim="tremble")],
          [P("board", x=.5, y=.42, s=.9, label="HAPPY BIRTHDAY|കിരൺ", anim="float")],
          [POP("?!", x=.22, y=.44, at=2.0, col="red", sound="scratch")], cam="punch", sounds=["drumroll@0.0"]),
        B("hall", "അമ്മ ഒട്ടും പതറിയില്ല. \"അത് കിരണിന്റെ വക സ്പെഷ്യൽ ആശംസയാ!\" അന്ന് മുതൽ വീട്ടിലെ ഗിഫ്റ്റ് പൊതിയുന്നത് ഞാനാ!",
          [C("amma", .62, "hips", "sly", look="left", pose2="point"), C("kiran", .25, "think", "sad", flip=True)],
          [], [POP("ഹ ഹ!", x=.5, y=.47, at=4.6, col="yellow", sound="rimshot")], speaker="amma", hold=0.9),
    ])

BAG = dict(
    job="20261211-2130", hook="ഒറ്റ വലി… കവർ മഴ!",
    question="നിങ്ങളുടെ വീട്ടിലും ഉണ്ടോ ഇങ്ങനെ ഒരു കവറുകളുടെ കവർ? 🛍️👇",
    cast={"appu": {"type": "boy", "shirt": "#f1c40f", "lower": "#2c3e50"},
          "amma": {"type": "woman", "shirt": "#27ae60", "lower": "saree"},
          "ammayi": {"type": "woman", "shirt": "#8e44ad", "lower": "saree"}},
    beats=[
        B("kitchen", "ഒറ്റ വലി… അടുക്കള മുഴുവൻ പ്ലാസ്റ്റിക് കവറുകളുടെ മഴ!",
          [C("appu", .35, "shock", "shock", anim="tremble")],
          [P("bag_stack", x=.7, y=.80, s=1.3, front=True), P("carry_bag", x=.8, y=.50, s=.7, anim="float"),
           P("carry_bag", x=.2, y=.45, s=.6, label="#e74c3c", anim="float")],
          [POP("ധും!!", x=.7, y=.47, at=.2, col="red", sound="crash")], fx=["lines"], cam="shake"),
        B("living_room", "സംഭവം ഇതാണ്. സ്കൂളിലേക്ക് ചെളി പിടിച്ച ബൂട്ട് കൊണ്ടുപോകാൻ എനിക്കൊരു കവർ വേണമായിരുന്നു.",
          [C("appu", .45, "hold", "neutral")], [P("shoes", hold="appu", s=.7, at=.40)], tag="FLASHBACK",
          sounds=["slide_down@0.0"]),
        B("kitchen", "എല്ലാ മലയാളി വീട്ടിലെയും പോലെ, ഞങ്ങളുടെ അടുക്കള വാതിലിനു പിന്നിലും ഉണ്ട് ഒരു മാസ്റ്റർ കവർ. കവറുകളുടെ കവർ!",
          [C("appu", .3, "point", "happy", flip=True)], [P("carry_bag", x=.7, y=.55, s=1.4)],
          [POP("കവറുകളുടെ കവർ!", x=.6, y=.47, at=3.2, col="yellow", sound="tada", size=70)], fx=["sparkle"]),
        B("kitchen", "അതിനകത്ത് ഇരുപത് വർഷത്തെ ചരിത്രം! തുണിക്കടയിലെ കവർ, ബേക്കറിയിലെ കവർ, ഗൾഫിൽ നിന്ന് വന്ന കവർ!",
          [C("appu", .5, "think", "shock")],
          [P("carry_bag", x=.2, y=.42, s=.6, label="#e74c3c", anim="float"), P("carry_bag", x=.5, y=.36, s=.6, label="#3498db", anim="float"),
           P("carry_bag", x=.8, y=.42, s=.6, label="#f1c40f", anim="float")],
          [POP("1998", x=.2, y=.58, at=1.0, col="white", sound="pop", size=80), POP("2005", x=.5, y=.52, at=2.2, col="white", sound="pop", size=80),
           POP("GULF", x=.8, y=.58, at=3.4, col="white", sound="pop", size=80)]),
        B("kitchen", "ഞാൻ ഒരൊറ്റ കവർ മാത്രമേ വലിച്ചുള്ളൂ. ബാക്കി നൂറെണ്ണം കൂടെ പോന്നു!",
          [C("appu", .3, "shock", "shock", anim="squash", flip=True)],
          [P("bag_stack", x=.68, y=.80, s=1.3, front=True, anim="shake")],
          [POP("ധും!!", x=.65, y=.48, at=1.8, col="red", sound="crash")], cam="shake"),
        B("kitchen", "അര മണിക്കൂർ കവർ ഖനനം. ഒടുവിൽ കിട്ടി, നല്ല കട്ടിയുള്ള ഒരു ചുവന്ന കവർ!",
          [C("appu", .45, "arms_up", "happy", anim="jump")],
          [P("carry_bag", x=.45, y=.33, s=.9, label="#e74c3c", anim="float"), P("bag_stack", x=.82, y=.82, s=.9, front=True)],
          [POP("കിട്ടി!", x=.75, y=.48, at=2.4, col="green", sound="tada")], fx=["sparkle:appu"]),
        B("kitchen", "അപ്പോഴാണ് പുറകിൽ ഒരു ചുമ. ഹ്മ്മ്… അമ്മ!",
          [C("appu", .3, "hold", "shock", flip=True), C("amma", .75, "hips", "sly", look="left")],
          [P("carry_bag", hold="appu", s=.6, label="#e74c3c", at=.45)],
          [POP("ഹ്മ്മ്…", x=.75, y=.47, at=1.2, col="white", sound="scratch")], cam="punch", speaker="amma"),
        B("kitchen", "\"അത് തൊടരുത്! അത് അമ്മായിക്ക് അച്ചാർ കൊടുത്തുവിടാൻ വെച്ച സ്പെഷ്യൽ കവറാ!\"",
          [C("appu", .3, "stand", "sad", flip=True), C("amma", .65, "hold", "angry", look="left", pose2="point")],
          [P("carry_bag", hold="amma", s=.6, label="#e74c3c", at=.5)], fx=["sweat:appu"], speaker="amma"),
        B("kitchen", "എന്നിട്ട് അമ്മ എനിക്ക് തന്നു, രണ്ടായിരത്തിപ്പതിനെട്ടിലെ ഒരു കവർ. അടിയിൽ ഒരു വലിയ ഓട്ട!",
          [C("appu", .4, "hold", "sad", anim="tremble")],
          [P("carry_bag", hold="appu", s=.7, label="#bdc3c7", at=.45), P("sign", hold="appu", s=.6, label="2018", at=.66)],
          [POP("ഓട്ട!", x=.75, y=.48, at=3.0, col="red", sound="sad_trombone")], sfx_gain=0.7),
        B("veranda", "അടുത്ത ആഴ്ച അമ്മായി വന്നു. കയ്യിൽ ദാ അതേ ചുവന്ന കവർ! കവർ നാട് ചുറ്റി തിരിച്ചെത്തി!",
          [C("ammayi", .7, "hold", "happy", look="left", talk=False), C("appu", .25, "shock", "shock", flip=True)],
          [P("carry_bag", hold="ammayi", s=.6, label="#e74c3c", at=.5)],
          [POP("ഹ ഹ!", x=.5, y=.47, at=3.6, col="yellow", sound="rimshot")], cam="punch", hold=0.9),
    ])


def apply(spec):
    p = ROOT / "jobs" / spec["job"] / "job.json"
    d = json.loads(p.read_text())
    d["story"]["cast"] = spec["cast"]
    d["story"]["format"] = "cartoon"
    d["story"]["version"] = 2
    d["script"]["hook_text"] = spec["hook"]
    d["script"]["question_ml"] = spec["question"]
    d["script"]["scenes"] = [{"id": f"S{i + 1}", "line_ml": line, "cartoon": c, "image_prompt": "", "video_prompt": ""}
                             for i, (line, c) in enumerate(spec["beats"])]
    d["voice"], d["stage"], d["blocked"] = {}, "script_ok", ""
    d["log"].append("rewritten as a 10-beat comic cartoon (v2)")
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2))
    print("wrote", spec["job"])


if __name__ == "__main__":
    apply(GIFT)
    apply(BAG)
