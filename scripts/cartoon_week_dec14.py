"""One-off: writes the cartoon-format reel jobs for 12-20 Dec 2026 (2 a day, 7 PM and 9:30 PM IST).
Run once: python scripts/cartoon_week_dec14.py   (refuses to overwrite an existing job)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from nk_agents.config import BRAND  # noqa: E402

FOLLOW = BRAND.follow_line
AI = BRAND.ai_disclosure


def C(who, x, pose="stand", face="neutral", **kw):
    return dict(who=who, x=x, pose=pose, face=face, **kw)


def P(kind, **kw):
    return dict(kind=kind, **kw)


def S(bg, chars, props=(), fx=(), cam="zoom_in", time="day", speaker=None, **kw):
    d = dict(bg=bg, time=time, chars=list(chars), props=list(props), fx=list(fx), cam=cam, **kw)
    if speaker:
        d["speaker"] = speaker
    return d


BOY = {"type": "boy", "shirt": "#f1c40f", "lower": "#2c3e50"}
AMMA = {"type": "woman", "shirt": "#27ae60", "lower": "saree"}
ACHAN = {"type": "man", "shirt": "#2c3e7a", "lower": "mundu"}

REELS = [
 # ------------------------------------------------------------------ 12 Dec
 dict(at="2026-12-12T19:00", title_en="Holiday Homework", title_ml="അവധിക്കാല ഹോംവർക്ക്", emoji="📚",
  premise="On the last night of the vacation the whole family finishes Appu's holiday homework; the teacher praises the handwriting, which is Achan's.",
  cast={"appu": BOY, "amma": AMMA, "achan": ACHAN, "teacher": {"type": "woman", "shirt": "#8e44ad", "lower": "saree"}},
  hook="നാളെ സ്കൂൾ! ഹോംവർക്ക് സീറോ!",
  lines=["വെക്കേഷന്റെ അവസാന രാത്രി… അപ്പു ഓർത്തു, ഹോംവർക്ക് ഒരു പേജ് പോലും എഴുതിയിട്ടില്ല!",
         "പിന്നെ വീട് മുഴുവൻ ഒരു ഫാക്ടറി ആയി. അമ്മ കണക്ക്, അച്ഛൻ കോപ്പി എഴുത്ത്!",
         "രാത്രി രണ്ടു മണിക്ക് അച്ഛൻ നാല്പത് പേജ് കോപ്പി എഴുതി തീർത്തു!",
         "പിറ്റേന്ന് ടീച്ചർ ബുക്ക് തുറന്നു നോക്കി, എല്ലാവരും ശ്വാസം അടക്കി നിന്നു.",
         "ടീച്ചർ പറഞ്ഞു, അപ്പൂ, കൈയക്ഷരം കൊള്ളാം! പക്ഷേ ഇത് നിന്റെ അച്ഛന്റെ പോലെ ഉണ്ടല്ലോ!"],
  scenes=[S("bedroom", [C("appu", .45, "shock", "shock", anim="tremble")], [P("book_stack", x=.75, y=.80, s=1.0, front=True)], ["exclaim:appu", "lines"], "punch", "night"),
          S("living_room", [C("amma", .22, "hold", "angry"), C("appu", .5, "hold", "sad"), C("achan", .8, "hold", "neutral", look="left")],
            [P("book", hold="amma", s=.5, at=.45), P("book", hold="appu", s=.45, at=.45), P("book", hold="achan", s=.5, at=.45)], [], "zoom_in", "night"),
          S("living_room", [C("achan", .5, "hold", "sleep", anim="nod")], [P("book_stack", x=.82, y=.80, s=1.0, front=True), P("book", hold="achan", s=.6, at=.45)], ["zzz:achan"], "zoom_in", "night"),
          S("classroom", [C("teacher", .65, "hold", "neutral", look="left"), C("appu", .28, "stand", "shock", anim="tremble")], [P("book", hold="teacher", s=.55, at=.48)], ["sweat:appu"], "zoom_in"),
          S("classroom", [C("teacher", .65, "point", "sly", look="left", flip=True), C("appu", .28, "shrug", "shock")], [P("book", x=.45, y=.45, s=.7, anim="float")], ["question:appu"], "punch", speaker="teacher")],
  question="നിങ്ങളുടെ ഹോംവർക്ക് ആരാണ് എഴുതി തന്നിരുന്നത്? സത്യം പറ 😂👇",
  caption="വെക്കേഷന്റെ അവസാന രാത്രി… വീട് മുഴുവൻ ഹോംവർക്ക് ഫാക്ടറി! പക്ഷേ ടീച്ചർ കണ്ടുപിടിച്ചത്? 😂",
  tags=["#schoolmemories", "#90skids", "#homework"]),
 dict(at="2026-12-12T21:30", title_en="The Barber's Only Style", title_ml="ബാർബറുടെ ഒരേയൊരു സ്റ്റൈൽ", emoji="✂️",
  premise="Appu shows the barber a film-star hairstyle photo; the barber nods and gives him exactly Achan's 20-year-old haircut.",
  cast={"appu": BOY, "achan": ACHAN, "barber": {"type": "man", "shirt": "#ecf0f1", "lower": "lungi"}},
  hook="പുതിയ ഹെയർസ്റ്റൈൽ വേണം!",
  lines=["അപ്പുവിന് ഒറ്റ ആഗ്രഹം, ഇത്തവണ പുതിയ സ്റ്റൈലിൽ മുടി വെട്ടണം!",
         "അച്ഛൻ ബാർബറോട് പറഞ്ഞു, ചെറുതാക്കി വെട്ടിക്കോ, പതിവുപോലെ.",
         "അപ്പു രഹസ്യമായി ഫോട്ടോ കാണിച്ചു, ദാ ഇതുപോലെ വേണം ചേട്ടാ!",
         "ബാർബർ ചിരിച്ചു തലയാട്ടി, ക്ലിക്ക് ക്ലിക്ക്… പത്തു മിനിറ്റ്!",
         "കണ്ണാടിയിൽ നോക്കിയപ്പോൾ, അതാ ഇരിക്കുന്നു, ഒരു കുഞ്ഞ് അച്ഛൻ!"],
  scenes=[S("barber", [C("appu", .5, "arms_up", "happy", anim="bounce")], [P("scissors", x=.78, y=.45, s=.7, anim="float")], ["sparkle:appu"], "punch"),
          S("barber", [C("achan", .3, "point", "neutral", flip=True), C("barber", .72, "hold", "happy", look="left", talk=False)], [P("scissors", hold="barber", s=.5, at=.5)], [], speaker="achan"),
          S("barber", [C("appu", .35, "hold", "sly", flip=True), C("barber", .72, "think", "neutral", look="left")], [P("phone", hold="appu", s=.5, at=.5)], ["question:barber"]),
          S("barber", [C("appu", .5, "stand", "shock", anim="tremble"), C("barber", .78, "hold", "happy", look="left", anim="nod")], [P("chair", x=.5, y=.80, s=1.1), P("scissors", hold="barber", s=.5, at=.55, anim="shake")], ["sweat:appu"]),
          S("barber", [C("appu", .3, "shock", "shock", hair="man"), C("achan", .72, "arms_up", "happy", look="left")], [], ["exclaim:appu", "lines"], "punch")],
  question="നിങ്ങളുടെ കുട്ടിക്കാലത്തെ ബാർബർ ഷോപ്പ് ഹെയർസ്റ്റൈൽ ഏതായിരുന്നു? 😂👇",
  caption="ഫോട്ടോ കാണിച്ച് സ്റ്റൈൽ ചോദിച്ചു… കിട്ടിയത് അച്ഛന്റെ ഇരുപത് വർഷം പഴക്കമുള്ള സ്റ്റൈൽ! ✂️😂",
  tags=["#haircut", "#barbershop", "#90skids"]),
 # ------------------------------------------------------------------ 13 Dec
 dict(at="2026-12-13T19:00", title_en="Amma's Six", title_ml="അമ്മയുടെ സിക്സർ", emoji="🏏",
  premise="Last ball, six needed; Amma storms in to call Appu for lunch, takes the bat to make a point and hits the ball out of the ground.",
  cast={"appu": BOY, "amma": {"type": "woman", "shirt": "#e84393", "lower": "saree"}, "friend": {"type": "boy", "shirt": "#3498db", "lower": "#7f8c8d"}},
  hook="ലാസ്റ്റ് ബോൾ! ആറ് റൺസ് വേണം!",
  lines=["ലാസ്റ്റ് ബോൾ, ജയിക്കാൻ ആറ് റൺസ്! മൈതാനം മുഴുവൻ ശ്വാസം അടക്കി നിൽക്കുന്നു!",
         "അപ്പോഴാണ് വരവ്… അപ്പൂ! ചോറ് തണുക്കുന്നു! ഇപ്പോൾ വന്നില്ലെങ്കിൽ…!",
         "ഒരു ബോൾ കൂടി അമ്മേ, പ്ലീസ്! അമ്മ ബാറ്റ് പിടിച്ചു വാങ്ങി.",
         "ഇതാണോ നിന്റെ കളി? ഇങ്ങനെയാ അടിക്കേണ്ടത്! എന്നു പറഞ്ഞ് ഒറ്റ അടി!",
         "ബോൾ ആകാശം കടന്നു! സിക്സർ! മാച്ച് ജയിച്ചു! അമ്മ ബാറ്റ് തിരിച്ചു തന്നു, ഇനി ചോറുണ്ണാൻ വാ!"],
  scenes=[S("ground", [C("appu", .3, "hold", "neutral", flip=True, anim="tremble"), C("friend", .75, "hold", "shock", look="left")], [P("bat", hold="appu", s=.6, at=.5), P("stumps", x=.12, y=.80, s=.7), P("ball", hold="friend", s=.6, at=.5)], ["sweat:appu"], "punch"),
          S("ground", [C("amma", .7, "hips", "angry", look="left", to_x=.55), C("appu", .25, "hold", "shock", flip=True)], [P("bat", hold="appu", s=.6, at=.5)], ["exclaim:appu"], "zoom_in", speaker="amma"),
          S("ground", [C("appu", .3, "hold", "sad", flip=True), C("amma", .62, "hold", "angry", look="left")], [P("bat", hold="amma", s=.6, at=.5)], ["question:appu"], speaker="appu"),
          S("ground", [C("amma", .5, "arms_up", "angry", anim="jump")], [P("bat", x=.62, y=.42, s=.7, anim="shake"), P("ball", x=.85, y=.25, s=.6, anim="float")], ["lines"], "shake", speaker="amma"),
          S("ground", [C("appu", .25, "arms_up", "shock", anim="jump"), C("friend", .5, "arms_up", "happy", anim="jump"), C("amma", .8, "hips", "happy", look="left")], [], ["sparkle", "exclaim:appu"], "punch")],
  question="കളിക്കുമ്പോൾ അമ്മ ചോറുണ്ണാൻ വിളിച്ചാൽ നിങ്ങൾ എന്തു ചെയ്യും? 😂🏏👇",
  caption="ലാസ്റ്റ് ബോൾ, ആറ് റൺസ് വേണം… അപ്പോഴാണ് അമ്മയുടെ എൻട്രി! 🏏😂",
  tags=["#cricket", "#gullycricket", "#90skids"]),
 dict(at="2026-12-13T21:30", title_en="The 11 PM Phone Call", title_ml="രാത്രി പതിനൊന്നിന്റെ ഫോൺ", emoji="☎️",
  premise="The family waits for the cheap night rate to call the Gulf uncle; at 10:59 the phone rings and it is the uncle calling them.",
  cast={"appu": BOY, "achan": ACHAN, "amma": AMMA},
  hook="രാത്രി 10:59! ആരും അനങ്ങരുത്!",
  lines=["പണ്ട് ഗൾഫിലേക്ക് ഫോൺ വിളിക്കാൻ രാത്രി പതിനൊന്ന് കഴിയണം, അപ്പോൾ റേറ്റ് കുറവാ!",
         "അച്ഛൻ വാച്ചിൽ നോക്കി ഫോണിനടുത്ത് കാവൽ ഇരുന്നു.",
         "അമ്മ പറയാനുള്ള കാര്യങ്ങൾ ഒരു കടലാസിൽ എഴുതി വെച്ചു. മൂന്ന് മിനിറ്റ് മാത്രം!",
         "പത്ത് അമ്പത്തൊമ്പത്… പെട്ടെന്ന് ഫോൺ ബെല്ലടിച്ചു! ട്രിങ് ട്രിങ്!",
         "ഗൾഫിലെ മാമനാ! അവിടെയും എല്ലാവരും റേറ്റ് കുറയാൻ കാത്തിരിക്കുകയായിരുന്നു!"],
  scenes=[S("living_room", [C("achan", .35, "think", "neutral", flip=True), C("appu", .72, "stand", "neutral", look="left")], [P("landline", x=.55, y=.68, s=.7), P("table", x=.55, y=.82, s=.9)], [], "punch", "night"),
          S("living_room", [C("achan", .4, "hold", "neutral", flip=True, anim="tremble")], [P("watch", hold="achan", s=.5, at=.5), P("landline", x=.72, y=.68, s=.7), P("table", x=.72, y=.82, s=.9)], ["sweat:achan"], "zoom_in", "night"),
          S("living_room", [C("amma", .45, "hold", "happy")], [P("envelope", hold="amma", s=.55, at=.45)], [], "zoom_in", "night"),
          S("living_room", [C("achan", .3, "shock", "shock", flip=True), C("amma", .75, "shock", "shock", look="left")], [P("landline", x=.52, y=.68, s=.7, anim="shake"), P("table", x=.52, y=.82, s=.9)], ["exclaim:achan", "lines"], "shake", "night"),
          S("living_room", [C("achan", .4, "hold", "happy", flip=True, talk=False), C("appu", .75, "arms_up", "happy", look="left", anim="bounce")], [P("landline", hold="achan", s=.5, at=.6)], ["sparkle:achan"], "zoom_in", "night")],
  question="നിങ്ങളുടെ വീട്ടിലെ ആദ്യത്തെ ലാൻഡ്‌ലൈൻ നമ്പർ ഓർമ്മയുണ്ടോ? ☎️👇",
  caption="ഗൾഫിലേക്ക് വിളിക്കാൻ രാത്രി പതിനൊന്ന് വരെ കാത്തിരുന്ന ആ കാലം! ☎️😂",
  tags=["#landline", "#gulfmalayali", "#nostalgia"]),
 # ------------------------------------------------------------------ 14 Dec
 dict(at="2026-12-14T19:00", title_en="The Gulf Bag", title_ml="ഗൾഫ് പെട്ടി", emoji="🧳",
  premise="Maaman returns from the Gulf; everyone waits for the big suitcase to open. Appu dreams of a video game and gets a pen.",
  cast={"appu": BOY, "maaman": {"type": "man", "shirt": "#ecf0f1", "lower": "#34495e"}, "amma": AMMA},
  hook="ഗൾഫ് പെട്ടി തുറക്കുന്നു!",
  lines=["ഗൾഫിൽ നിന്ന് മാമൻ വന്നു! വീട് മുഴുവൻ ആ വലിയ പെട്ടിക്ക് ചുറ്റും!",
         "അപ്പു സ്വപ്നം കണ്ടു, വീഡിയോ ഗെയിം, റിമോട്ട് കാർ, ഒരു വാച്ച്!",
         "ആദ്യം അമ്മയ്ക്ക് സാരി, പിന്നെ എല്ലാവർക്കും സെന്റ്. വീട് മുഴുവൻ ഗൾഫ് മണം!",
         "അവസാനം മാമൻ പറഞ്ഞു, അപ്പൂ, നിനക്ക് ഒരു സ്പെഷ്യൽ സാധനം!",
         "ഒരു പേന! നാല് കളർ ഉള്ള പേന! പക്ഷേ ക്ലാസിൽ അപ്പു ആയിരുന്നു രാജാവ്!"],
  scenes=[S("living_room", [C("appu", .25, "arms_up", "happy", anim="jump"), C("maaman", .7, "hold", "happy", look="left")], [P("suitcase", x=.5, y=.80, s=1.0, front=True)], ["sparkle"], "punch"),
          S("living_room", [C("appu", .5, "think", "happy")], [P("watch", x=.25, y=.38, s=.6, anim="float"), P("phone", x=.75, y=.38, s=.6, anim="float")], ["hearts:appu"], "zoom_in"),
          S("living_room", [C("amma", .3, "hold", "happy", flip=True), C("maaman", .72, "hold", "happy", look="left")], [P("perfume", hold="maaman", s=.5, at=.5), P("suitcase", x=.5, y=.84, s=.9, front=True)], ["sparkle:amma"]),
          S("living_room", [C("appu", .3, "stand", "shock", flip=True, anim="tremble"), C("maaman", .7, "hold", "sly", look="left")], [P("suitcase", x=.5, y=.84, s=.9, front=True)], ["question:appu"], speaker="maaman"),
          S("classroom", [C("appu", .5, "arms_up", "happy", anim="bounce")], [P("pen", x=.5, y=.42, s=.9, anim="float")], ["sparkle:appu"], "punch")],
  question="ഗൾഫിൽ നിന്ന് നിങ്ങൾക്ക് കിട്ടിയ ആദ്യ സമ്മാനം എന്തായിരുന്നു? 🧳👇",
  caption="ഗൾഫ് പെട്ടി തുറക്കുമ്പോൾ ഉള്ള ആ ടെൻഷൻ… അപ്പുവിന് കിട്ടിയത്? 🧳😂",
  tags=["#gulfmalayali", "#gulfbag", "#90skids"]),
 dict(at="2026-12-14T21:30", title_en="The Kerchief Booking", title_ml="തൂവാല ബുക്കിംഗ്", emoji="🚌",
  premise="Achan reserves a bus seat by throwing his kerchief through the window; inside, three kerchiefs are already on the same seat.",
  cast={"appu": BOY, "achan": ACHAN, "uncle": {"type": "grandpa", "shirt": "#f39c12", "lower": "mundu"}},
  hook="സീറ്റ് പിടിക്കാൻ ഒരു തൂവാല!",
  lines=["ബസ് സ്റ്റാൻഡിൽ ബസ് വന്നു! ആളുകൾ ഇടിച്ചുകയറുന്നു!",
         "അച്ഛന് ഒരു സൂത്രം ഉണ്ട്! ജനലിലൂടെ തൂവാല ഇട്ട് സീറ്റ് ബുക്ക് ചെയ്യും!",
         "ഹാവൂ! സീറ്റ് നമ്മുടേതായി! അച്ഛൻ അഭിമാനത്തോടെ ഉള്ളിൽ കയറി.",
         "പക്ഷേ ആ സീറ്റിൽ ദാ കിടക്കുന്നു, മൂന്ന് തൂവാലയും ഒരു ബാഗും!",
         "അവസാനം സീറ്റിൽ ഇരുന്നത് ആരാണെന്നോ? തൂവാലയൊന്നും ഇടാത്ത ഒരു അപ്പൂപ്പൻ!"],
  scenes=[S("bus", [C("achan", .3, "sneak", "angry", anim="tremble"), C("appu", .65, "shock", "shock")], [P("bus_seat", x=.5, y=.86, s=1.2, front=True)], ["lines"], "punch"),
          S("bus", [C("achan", .4, "point", "sly")], [P("kerchief", x=.72, y=.45, s=.8, anim="float")], ["sparkle:achan"]),
          S("bus", [C("achan", .35, "arms_up", "happy", to_x=.55), C("appu", .75, "stand", "happy", look="left")], [P("bus_seat", x=.45, y=.9, s=1.1, front=True)]),
          S("bus", [C("achan", .3, "shock", "shock", flip=True)], [P("bus_seat", x=.65, y=.86, s=1.1), P("kerchief", x=.55, y=.74, s=.5), P("kerchief", x=.68, y=.72, s=.5), P("kerchief", x=.8, y=.74, s=.5)], ["exclaim:achan"], "punch", focus_x=.7),
          S("bus", [C("uncle", .6, "stand", "happy", look="left", dy=.0), C("achan", .25, "shrug", "sad", flip=True)], [P("bus_seat", x=.62, y=.88, s=1.1, front=True)], ["sweat:achan"], speaker=None)],
  question="ബസിൽ സീറ്റ് പിടിക്കാൻ നിങ്ങൾ എന്താ ഇട്ടിരുന്നത്? തൂവാലയോ ബാഗോ? 🚌👇",
  caption="ജനലിലൂടെ തൂവാല ഇട്ട് സീറ്റ് ബുക്കിംഗ്… ഇത് ഇപ്പോഴും നടക്കുന്നുണ്ടോ? 🚌😂",
  tags=["#ksrtc", "#busjourney", "#keralalife"]),
 # ------------------------------------------------------------------ 15 Dec
 dict(at="2026-12-15T19:00", title_en="The Marks Question", title_ml="മാർക്ക് എത്രയാ?", emoji="📝",
  premise="At a wedding every relative asks Appu his marks; he finally asks the loudest uncle about his own son's marks and the uncle disappears.",
  cast={"appu": BOY, "uncle": {"type": "man", "shirt": "#d35400", "lower": "mundu"}, "aunty": {"type": "woman", "shirt": "#16a085", "lower": "saree"}},
  hook="മോനേ, മാർക്ക് എത്രയാ?",
  lines=["കല്യാണവീട്ടിൽ കയറിയതേ ഉള്ളൂ… ആദ്യ ചോദ്യം, മോനേ, മാർക്ക് എത്രയാ?",
         "അമ്മായി ചോദിച്ചു, വല്യമ്മ ചോദിച്ചു, ഫോട്ടോഗ്രാഫർ വരെ ചോദിച്ചു!",
         "ഏറ്റവും ഉച്ചത്തിൽ ചോദിച്ചത് ദിവാകരൻ മാമൻ. എഞ്ചിനീയറിങ് എൻട്രൻസ് എഴുതുന്നില്ലേ?",
         "അപ്പു ചിരിച്ചു കൊണ്ട് ചോദിച്ചു, മാമാ, മാമന്റെ മോന്റെ മാർക്ക് എത്രയാ?",
         "മാമൻ പെട്ടെന്ന് ഓർത്തു, അയ്യോ, സദ്യ തുടങ്ങി! പിന്നെ മാമനെ കണ്ടിട്ടില്ല!"],
  scenes=[S("hall", [C("appu", .3, "stand", "shock", flip=True), C("uncle", .72, "point", "happy", look="left")], [], ["question:uncle"], "punch", speaker="uncle"),
          S("hall", [C("aunty", .25, "point", "happy", flip=True), C("appu", .55, "stand", "sad", anim="tremble"), C("uncle", .85, "point", "happy", look="left")], [], ["sweat:appu"]),
          S("hall", [C("uncle", .6, "point", "angry", look="left"), C("appu", .25, "stand", "sad", flip=True)], [], ["exclaim:uncle"], speaker="uncle"),
          S("hall", [C("appu", .3, "hips", "sly", flip=True), C("uncle", .72, "stand", "shock", look="left", anim="tremble")], [], ["sweat:uncle"], "punch", speaker="appu"),
          S("hall", [C("uncle", .6, "sneak", "shock", to_x=1.1, anim="tiptoe"), C("appu", .25, "arms_up", "happy", anim="bounce")], [P("plate", x=.75, y=.78, s=.8)], ["sparkle:appu"])],
  question="കല്യാണവീട്ടിൽ നിങ്ങളോട് ഏറ്റവും കൂടുതൽ ചോദിച്ച ചോദ്യം ഏതാ? 😂👇",
  caption="കല്യാണവീട്ടിലെ ആ ഫേമസ് ചോദ്യം… ഇത്തവണ അപ്പു തിരിച്ചു ചോദിച്ചു! 📝😂",
  tags=["#relatives", "#keralawedding", "#exammarks"]),
 dict(at="2026-12-15T21:30", title_en="The Motor Switch", title_ml="മോട്ടോർ സ്വിച്ച്", emoji="💧",
  premise="Achan switches on the water motor and posts Appu at the tank tap to shout when it overflows; the whole street ends up shouting.",
  cast={"appu": BOY, "achan": ACHAN, "neighbour": {"type": "woman", "shirt": "#e67e22", "lower": "saree"}},
  hook="മോട്ടോർ ഓൺ! ടാങ്ക് കാവൽ!",
  lines=["രാവിലെ അച്ഛൻ മോട്ടോർ ഓൺ ആക്കി. ഇനി തുടങ്ങുന്നു വീട്ടിലെ ഏറ്റവും വലിയ ഡ്യൂട്ടി!",
         "അപ്പുവിന്റെ ജോലി, ടാങ്ക് നിറഞ്ഞ് വെള്ളം വരുമ്പോൾ ഉറക്കെ വിളിച്ചു പറയണം!",
         "അര മണിക്കൂർ കാത്തിരുന്നു. ഒന്നും വരുന്നില്ല. അപ്പു ഉറക്കം തൂങ്ങി.",
         "പെട്ടെന്ന് അയൽവക്കത്തെ ചേച്ചി ഓടി വന്നു വിളിച്ചു, വെള്ളം പോകുന്നേ!",
         "അച്ഛൻ ഓടി വന്നപ്പോൾ മുറ്റം മുഴുവൻ സ്വിമ്മിംഗ് പൂൾ! അപ്പു അപ്പോഴും നല്ല ഉറക്കത്തിൽ!"],
  scenes=[S("yard", [C("achan", .4, "point", "happy")], [P("tap", x=.75, y=.6, s=.8)], ["sparkle:achan"], "punch"),
          S("yard", [C("appu", .4, "hips", "happy"), C("achan", .75, "point", "neutral", look="left")], [P("tap", x=.15, y=.6, s=.8)], [], speaker="achan"),
          S("yard", [C("appu", .45, "stand", "sleep", anim="nod")], [P("tap", x=.15, y=.6, s=.8), P("chair", x=.45, y=.8, s=1.0)], ["zzz:appu"]),
          S("yard", [C("neighbour", .7, "shock", "shock", look="left", anim="jump")], [P("tap", x=.2, y=.6, s=.8, label="on")], ["exclaim:neighbour", "lines"], "shake", speaker="neighbour"),
          S("yard", [C("achan", .7, "shock", "shock", look="left"), C("appu", .3, "stand", "sleep", anim="nod")], [P("tap", x=.12, y=.6, s=.8, label="on")], ["zzz:appu", "exclaim:achan", "flood"], "punch")],
  question="നിങ്ങളുടെ വീട്ടിലെ മോട്ടോർ ഡ്യൂട്ടി ആരുടേതായിരുന്നു? 💧👇",
  caption="മോട്ടോർ ഓൺ ആക്കിയാൽ പിന്നെ ടാങ്ക് കാവൽ… ഓരോ വീട്ടിലും ഒരു അപ്പു ഉണ്ട്! 💧😂",
  tags=["#watertank", "#keralahome", "#middleclass"]),
 # ------------------------------------------------------------------ 16 Dec
 dict(at="2026-12-16T19:00", title_en="The Gas Cylinder Shake", title_ml="ഗ്യാസ് കുറ്റി കുലുക്കൽ", emoji="🔥",
  premise="The gas runs out mid-cooking; Achan tilts and shakes the cylinder for one more week of cooking, a family tradition.",
  cast={"amma": AMMA, "achan": ACHAN, "appu": BOY},
  hook="ഗ്യാസ് തീർന്നു! ചോറ് പകുതി!",
  lines=["ചോറ് പകുതി വെന്തപ്പോൾ… പ്ഫ്! ഗ്യാസ് തീർന്നു!",
         "അമ്മ വിളിച്ചു, ഏയ്, ഗ്യാസ് കഴിഞ്ഞു! ബുക്ക് ചെയ്തിട്ട് പത്ത് ദിവസം ആയി!",
         "അച്ഛൻ വന്നു, ഒരു ഡോക്ടറെ പോലെ കുറ്റി പരിശോധിച്ചു.",
         "പിന്നെ അച്ഛന്റെ സ്പെഷ്യൽ ടെക്നിക്! ചെരിച്ച്, കുലുക്കി, ഒരു ഡാൻസ്!",
         "ദാ തീ കത്തി! ആ കുറ്റിയിൽ ഒരാഴ്ച കൂടി പാചകം നടന്നു! ഗ്യാസ് വണ്ടി വന്നപ്പോഴും തീർന്നിട്ടില്ല!"],
  scenes=[S("kitchen", [C("amma", .4, "shock", "shock", anim="tremble")], [P("cylinder", x=.78, y=.76, s=.9)], ["exclaim:amma", "lines"], "punch"),
          S("kitchen", [C("amma", .35, "hips", "angry", flip=True)], [P("cylinder", x=.75, y=.76, s=.9)], ["sweat:amma"], speaker="amma"),
          S("kitchen", [C("achan", .45, "think", "neutral", look="right")], [P("cylinder", x=.75, y=.76, s=.9)], ["question:achan"]),
          S("kitchen", [C("achan", .5, "hold", "angry", anim="shake"), C("appu", .85, "shock", "shock", look="left")], [P("cylinder", hold="achan", s=.7, at=.45, anim="shake")], ["lines"], "shake"),
          S("kitchen", [C("amma", .3, "arms_up", "happy", anim="bounce", flip=True), C("achan", .72, "hips", "happy", look="left")], [P("lamp", x=.5, y=.62, s=.8)], ["sparkle:achan"], "punch")],
  question="നിങ്ങളുടെ വീട്ടിലും ഗ്യാസ് കുറ്റി കുലുക്കാറുണ്ടോ? സത്യം പറ 😂👇",
  caption="ഗ്യാസ് തീർന്നാൽ അച്ഛന്റെ സ്പെഷ്യൽ ടെക്നിക്… ചെരിക്കൽ, കുലുക്കൽ! 🔥😂",
  tags=["#gascylinder", "#keralakitchen", "#middleclass"]),
 dict(at="2026-12-16T21:30", title_en="The Tuition Umpire", title_ml="ട്യൂഷൻ മാഷ് അമ്പയർ", emoji="🏏",
  premise="Appu bunks tuition for a Sunday match; the guest umpire walks in and it is the tuition master.",
  cast={"appu": BOY, "friend": {"type": "boy", "shirt": "#3498db", "lower": "#7f8c8d"}, "mash": {"type": "grandpa", "shirt": "#ecf0f1", "lower": "mundu"}},
  hook="ട്യൂഷൻ കട്ട്! മാച്ച് ഉണ്ട്!",
  lines=["ഞായറാഴ്ച ട്യൂഷൻ. പക്ഷേ അതേ സമയം ഫൈനൽ മാച്ച്! അപ്പു ഒരു പ്ലാൻ ഇട്ടു!",
         "വയറുവേദന എന്ന് പറഞ്ഞ് ട്യൂഷൻ കട്ട് ചെയ്ത് നേരെ ഗ്രൗണ്ടിലേക്ക്!",
         "ടോസ് ഇട്ടു. ഇന്ന് ഒരു സ്പെഷ്യൽ അമ്പയർ ഉണ്ടെന്ന് കൂട്ടുകാർ പറഞ്ഞു.",
         "അമ്പയർ ഗ്രൗണ്ടിലേക്ക് നടന്നു വന്നു… അത് ട്യൂഷൻ മാഷ്!",
         "മാഷ് പറഞ്ഞു, വയറുവേദന മാറിയല്ലോ! ആദ്യ ബോളിൽ തന്നെ, ഔട്ട്!"],
  scenes=[S("ground", [C("appu", .45, "think", "sly")], [P("book", x=.2, y=.42, s=.6, anim="float"), P("bat", x=.8, y=.42, s=.6, anim="float")], ["question:appu"], "punch"),
          S("ground", [C("appu", .1, "hold", "happy", to_x=.6, anim="bounce")], [P("bat", hold="appu", s=.55, at=.5)], ["sparkle:appu"]),
          S("ground", [C("appu", .3, "hold", "happy", flip=True), C("friend", .72, "point", "happy", look="left")], [P("bat", hold="appu", s=.55, at=.5), P("stumps", x=.12, y=.8, s=.6)], [], speaker="friend"),
          S("ground", [C("mash", .9, "stand", "sly", to_x=.68, look="left"), C("appu", .28, "hold", "shock", flip=True, anim="tremble")], [P("bat", hold="appu", s=.55, at=.5)], ["exclaim:appu", "lines"], "punch"),
          S("ground", [C("mash", .65, "point", "sly", look="left", flip=True), C("appu", .28, "shrug", "sad", flip=True)], [P("stumps", x=.12, y=.8, s=.6), P("ball", x=.45, y=.55, s=.6, anim="float")], ["sweat:appu"], speaker="mash")],
  question="ട്യൂഷൻ കട്ട് ചെയ്ത് നിങ്ങൾ എവിടെ പോയിട്ടുണ്ട്? 😂🏏👇",
  caption="ട്യൂഷൻ കട്ട് ചെയ്ത് ഫൈനൽ മാച്ച്… പക്ഷേ അമ്പയർ ആരാണെന്ന് നോക്ക്! 🏏😂",
  tags=["#cricket", "#tuition", "#90skids"]),
 # ------------------------------------------------------------------ 17 Dec
 dict(at="2026-12-17T19:00", title_en="Name on the Steel Glass", title_ml="സ്റ്റീൽ ഗ്ലാസിലെ പേര്", emoji="🥛",
  premise="Amma engraves names on every steel vessel so none goes missing at functions; at a neighbour's function they are served in Amma's own glasses.",
  cast={"amma": AMMA, "appu": BOY, "neighbour": {"type": "woman", "shirt": "#e67e22", "lower": "saree"}},
  hook="ഓരോ ഗ്ലാസിലും അമ്മയുടെ പേര്!",
  lines=["അമ്മയുടെ ഒരു നിയമം, വീട്ടിലെ ഓരോ സ്റ്റീൽ പാത്രത്തിലും പേര് കൊത്തണം!",
         "കല്യാണത്തിനും പരിപാടിക്കും കൊടുത്താൽ തിരിച്ചു കിട്ടണ്ടേ? അതാ കാരണം!",
         "അങ്ങനെ ഒരു ദിവസം അയൽവക്കത്തെ വീട്ടിൽ ഒരു പിറന്നാൾ പരിപാടി.",
         "ചേച്ചി സ്നേഹത്തോടെ പായസം തന്നു. ഗ്ലാസ് കയ്യിൽ എടുത്തപ്പോൾ…",
         "അതിൽ എഴുതിയിരിക്കുന്നു, സുമതി! അമ്മയുടെ പേര്! മൂന്ന് വർഷം മുമ്പ് കാണാതായ ഗ്ലാസ്!"],
  scenes=[S("kitchen", [C("amma", .45, "hold", "sly", anim="nod")], [P("glass", hold="amma", s=.6, at=.5), P("glass", x=.8, y=.72, s=.6), P("glass", x=.9, y=.72, s=.6)], ["sparkle:amma"], "punch"),
          S("kitchen", [C("amma", .35, "point", "angry", flip=True), C("appu", .75, "stand", "neutral", look="left")], [P("glass", x=.55, y=.5, s=.6, anim="float")], [], speaker="amma"),
          S("veranda", [C("appu", .3, "stand", "happy", flip=True), C("amma", .55, "stand", "happy", flip=True), C("neighbour", .82, "wave", "happy", look="left", anim="wave")], [], ["sparkle"]),
          S("living_room", [C("neighbour", .7, "hold", "happy", look="left"), C("amma", .3, "hold", "happy", flip=True)], [P("glass", hold="amma", s=.55, at=.48)], []),
          S("living_room", [C("amma", .3, "shock", "shock", flip=True), C("neighbour", .72, "stand", "sad", look="left", anim="tremble")], [P("sign", x=.5, y=.42, s=.8, label="സുമതി", anim="float")], ["exclaim:amma", "sweat:neighbour"], "punch", speaker=None)],
  question="നിങ്ങളുടെ വീട്ടിലെ സ്റ്റീൽ പാത്രത്തിൽ ആരുടെ പേരാ കൊത്തിയിരിക്കുന്നത്? 🥛👇",
  caption="ഓരോ സ്റ്റീൽ ഗ്ലാസിലും പേര് കൊത്തുന്നത് എന്തിനാണെന്ന് ഇപ്പോൾ മനസ്സിലായി! 🥛😂",
  tags=["#steelvessels", "#keralahome", "#middleclass"]),
 dict(at="2026-12-17T21:30", title_en="Be Kind, Rewind", title_ml="കാസറ്റ് റീവൈൻഡ്", emoji="📼",
  premise="Appu returns a rented video cassette without rewinding; the shop owner lectures him, then plays his own tape, which is also not rewound.",
  cast={"appu": BOY, "shopman": {"type": "man", "shirt": "#e74c3c", "lower": "lungi"}},
  hook="കാസറ്റ് റീവൈൻഡ് ചെയ്തോ?",
  lines=["പണ്ട് വീഡിയോ കാസറ്റ് വാടകയ്ക്ക് എടുക്കുന്നത് ഒരു ഉത്സവം ആയിരുന്നു!",
         "രാത്രി മുഴുവൻ സിനിമ കണ്ടു. രാവിലെ അപ്പു കാസറ്റ് തിരിച്ചു കൊടുക്കാൻ ഓടി.",
         "കടക്കാരൻ ചേട്ടൻ ചോദിച്ചു, റീവൈൻഡ് ചെയ്തോ? അഞ്ചു രൂപ ഫൈൻ!",
         "ചേട്ടൻ ഒരു ക്ലാസ് എടുത്തു, കാസറ്റ് എപ്പോഴും തുടക്കത്തിൽ ആക്കി വെക്കണം!",
         "എന്നിട്ട് സ്വന്തം കാസറ്റ് ഇട്ടു… അത് തുടങ്ങിയത് സിനിമയുടെ ക്ലൈമാക്സിൽ നിന്ന്!"],
  scenes=[S("shop", [C("appu", .5, "arms_up", "happy", anim="jump")], [P("cassette", x=.5, y=.42, s=.8, anim="float")], ["sparkle:appu"], "punch"),
          S("shop", [C("appu", .1, "hold", "happy", to_x=.45, anim="bounce")], [P("cassette", hold="appu", s=.5, at=.5)]),
          S("shop", [C("appu", .3, "hold", "shock", flip=True), C("shopman", .72, "point", "angry", look="left")], [P("cassette", hold="appu", s=.5, at=.5)], ["exclaim:appu"], speaker="shopman"),
          S("shop", [C("shopman", .6, "point", "angry", look="left", anim="nod"), C("appu", .25, "stand", "sad", flip=True)], [P("cassette", x=.45, y=.42, s=.6, anim="float")], ["sweat:appu"], speaker="shopman"),
          S("shop", [C("shopman", .65, "shock", "shock", look="left"), C("appu", .25, "hips", "sly", flip=True)], [P("tv", x=.45, y=.5, s=.8)], ["exclaim:shopman", "lines"], "punch", speaker=None)],
  question="നിങ്ങൾ അവസാനം വാടകയ്ക്ക് എടുത്ത കാസറ്റ് ഏത് സിനിമയായിരുന്നു? 📼👇",
  caption="കാസറ്റ് റീവൈൻഡ് ചെയ്യാതെ കൊടുത്താൽ ഫൈൻ… പക്ഷേ കടക്കാരന്റെ കാസറ്റോ? 📼😂",
  tags=["#videocassette", "#90skids", "#nostalgia"]),
 # ------------------------------------------------------------------ 18 Dec
 dict(at="2026-12-18T19:00", title_en="The Last Piece of Fish", title_ml="അവസാനത്തെ മീൻ കഷണം", emoji="🐟",
  premise="Everyone politely refuses the last piece of fried fish at dinner; while they argue about who should take it, the cat takes it.",
  cast={"appu": BOY, "amma": AMMA, "achan": ACHAN},
  hook="ഒരു മീൻ കഷണം, മൂന്ന് പേർ!",
  lines=["ഊണ് മേശയിൽ ഒരു കഷണം മീൻ വറുത്തത് മാത്രം ബാക്കി!",
         "അച്ഛൻ പറഞ്ഞു, എനിക്ക് വയറു നിറഞ്ഞു, അപ്പു എടുത്തോ.",
         "അപ്പു പറഞ്ഞു, വേണ്ട, അമ്മ എടുത്തോ. അമ്മ പറഞ്ഞു, എനിക്ക് വേണ്ട, അച്ഛൻ എടുത്തോ!",
         "പത്ത് മിനിറ്റ് ത്യാഗ മത്സരം! ആരും എടുക്കുന്നില്ല!",
         "അപ്പോഴാണ് മേശക്കടിയിൽ നിന്ന് ഒരാൾ വന്നത്. പൂച്ച! കഷണവും കൊണ്ട് ഒറ്റ ഓട്ടം!"],
  scenes=[S("dining", [C("appu", .2, "stand", "shock", flip=True), C("amma", .5, "stand", "neutral"), C("achan", .8, "stand", "neutral", look="left")], [P("fish_plate", x=.5, y=.7, s=.9, front=True)], ["sparkle"], "punch", "night"),
          S("dining", [C("achan", .7, "hold", "happy", look="left"), C("appu", .3, "stand", "neutral", flip=True)], [P("fish_plate", x=.5, y=.7, s=.8, front=True)], [], "zoom_in", "night", speaker="achan"),
          S("dining", [C("appu", .2, "point", "happy", flip=True), C("amma", .5, "point", "happy", flip=True), C("achan", .8, "shrug", "happy", look="left")], [P("fish_plate", x=.5, y=.72, s=.8, front=True)], ["question"], "zoom_in", "night"),
          S("dining", [C("appu", .2, "hips", "angry", flip=True), C("amma", .5, "hips", "angry"), C("achan", .8, "hips", "angry", look="left")], [P("fish_plate", x=.5, y=.72, s=.8, front=True)], ["sweat:achan"], "shake", "night"),
          S("dining", [C("appu", .2, "shock", "shock", flip=True), C("amma", .5, "shock", "shock"), C("achan", .8, "shock", "shock", look="left")], [P("cat", x=.5, y=.8, s=.8, front=True, anim="shake"), P("fish_plate", x=.55, y=.62, s=.5, anim="float")], ["exclaim:amma", "lines"], "punch", "night", speaker=None)],
  question="നിങ്ങളുടെ വീട്ടിൽ അവസാനത്തെ കഷണം ആരാ എടുക്കാറ്? 🐟👇",
  caption="അവസാനത്തെ മീൻ കഷണത്തിനായി ത്യാഗ മത്സരം… വിജയി ആരാണെന്ന് നോക്ക്! 🐟😂",
  tags=["#fishfry", "#keralafood", "#family"]),
 dict(at="2026-12-18T21:30", title_en="Sunday Oil Bath", title_ml="ഞായറാഴ്ച എണ്ണ തേപ്പ്", emoji="🛁",
  premise="Every Sunday Amma oils Appu's hair for the head bath; he escapes to play cricket with oily hair and becomes the 'styled' star of the team.",
  cast={"appu": BOY, "amma": AMMA, "friend": {"type": "boy", "shirt": "#3498db", "lower": "#7f8c8d"}},
  hook="ഞായറാഴ്ച രാവിലെ എണ്ണ കുപ്പി!",
  lines=["ഞായറാഴ്ച രാവിലെ അമ്മ എണ്ണ കുപ്പിയുമായി വന്നാൽ, അപ്പുവിന്റെ ഹൃദയം നിലയ്ക്കും!",
         "അര കുപ്പി വെളിച്ചെണ്ണ തലയിൽ! ഇനി ഒരു മണിക്കൂർ കഴിഞ്ഞേ കുളിക്കാവൂ!",
         "പുറത്ത് കൂട്ടുകാർ ക്രിക്കറ്റ് കളിക്കുന്നു! അപ്പു പതുക്കെ ചാടി.",
         "ഗ്രൗണ്ടിൽ എത്തിയപ്പോൾ എല്ലാവരും നോക്കി. അയ്യോ, കളിയാക്കുമോ?",
         "കൂട്ടുകാരൻ പറഞ്ഞു, എടാ, എന്തൊരു ഹെയർസ്റ്റൈൽ! സിനിമാ ഹീറോയെ പോലെ! പിറ്റേ ഞായർ എല്ലാവരും എണ്ണ തേച്ചു വന്നു!"],
  scenes=[S("yard", [C("amma", .7, "hold", "sly", look="left"), C("appu", .3, "shock", "shock", flip=True, anim="tremble")], [P("bottle", hold="amma", s=.55, at=.5)], ["exclaim:appu"], "punch"),
          S("yard", [C("appu", .45, "stand", "sad"), C("amma", .75, "hold", "happy", look="left", anim="nod")], [P("bottle", x=.45, y=.3, s=.6, anim="float")], ["sweat:appu"]),
          S("yard", [C("appu", .3, "sneak", "sly", to_x=1.05, anim="tiptoe")], [P("bat", x=.8, y=.42, s=.6, anim="float")], []),
          S("ground", [C("appu", .3, "stand", "shock", flip=True), C("friend", .72, "stand", "shock", look="left")], [P("stumps", x=.5, y=.8, s=.6)], ["question:appu"]),
          S("ground", [C("friend", .7, "point", "happy", look="left"), C("appu", .3, "arms_up", "happy", anim="bounce")], [], ["sparkle:appu"], "punch", speaker="friend")],
  question="ഞായറാഴ്ച എണ്ണ തേച്ചു കുളി നിങ്ങളുടെ വീട്ടിലും ഉണ്ടായിരുന്നോ? 🛁👇",
  caption="ഞായറാഴ്ച എണ്ണ തേപ്പിൽ നിന്ന് രക്ഷപ്പെട്ട അപ്പു… പക്ഷേ ട്വിസ്റ്റ് ഗ്രൗണ്ടിൽ! 🛁😂",
  tags=["#coconutoil", "#sundaymemories", "#90skids"]),
 # ------------------------------------------------------------------ 19 Dec
 dict(at="2026-12-19T19:00", title_en="The Newspaper Neighbour", title_ml="പത്രം വായിക്കുന്ന അയൽക്കാരൻ", emoji="📰",
  premise="Every morning the neighbour borrows Achan's newspaper before Achan reads it; Achan finally cancels the paper, and next day finds the neighbour also cancelled his.",
  cast={"achan": ACHAN, "neighbour": {"type": "man", "shirt": "#16a085", "lower": "checked"}, "appu": BOY},
  hook="നമ്മുടെ പത്രം, ആദ്യം വായന അവർക്ക്!",
  lines=["എല്ലാ ദിവസവും രാവിലെ പത്രം വരും. പക്ഷേ ആദ്യം വായിക്കുന്നത് അയൽക്കാരൻ കുട്ടേട്ടൻ!",
         "ഒന്ന് നോക്കിയിട്ട് തരാം എന്ന് പറഞ്ഞ് കൊണ്ടുപോകും. തിരിച്ചു കിട്ടുന്നത് ഉച്ചയ്ക്ക്!",
         "അച്ഛൻ തീരുമാനിച്ചു, നാളെ മുതൽ പത്രം നിർത്തി!",
         "പിറ്റേന്ന് രാവിലെ കുട്ടേട്ടൻ വന്നു. പത്രം ഇല്ല!",
         "കുട്ടേട്ടൻ പറഞ്ഞു, അയ്യോ, ഞാനും എന്റെ പത്രം നിർത്തി! ഇത് വായിക്കാമല്ലോ എന്ന് കരുതി!"],
  scenes=[S("veranda", [C("neighbour", .7, "hold", "happy", look="left"), C("achan", .25, "stand", "sad", flip=True)], [P("newspaper", hold="neighbour", s=.55, at=.45)], ["sweat:achan"], "punch"),
          S("veranda", [C("neighbour", .5, "hold", "happy", to_x=1.1)], [P("newspaper", hold="neighbour", s=.55, at=.45)], [], speaker="neighbour"),
          S("living_room", [C("achan", .45, "point", "angry")], [P("newspaper", x=.75, y=.45, s=.7, anim="shake")], ["exclaim:achan"], "punch"),
          S("veranda", [C("neighbour", .65, "shrug", "shock", look="left"), C("achan", .28, "hips", "sly", flip=True)], [], ["question:neighbour"]),
          S("veranda", [C("neighbour", .65, "shrug", "sad", look="left"), C("achan", .28, "shock", "shock", flip=True), C("appu", .5, "stand", "happy", scale=.9)], [], ["exclaim:achan", "lines"], "punch", speaker="neighbour")],
  question="നിങ്ങളുടെ വീട്ടിലെ പത്രം ആദ്യം വായിക്കുന്നത് ആരാ? 📰👇",
  caption="പത്രം നമ്മുടേത്, ആദ്യ വായന അയൽക്കാരന്റേത്… അച്ഛന്റെ പ്രതികാരം! 📰😂",
  tags=["#newspaper", "#neighbours", "#keralalife"]),
 dict(at="2026-12-19T21:30", title_en="Mosquito Bat Champion", title_ml="കൊതുക് ബാറ്റ് ചാമ്പ്യൻ", emoji="🦟",
  premise="Achan buys an electric mosquito bat and practises like a tennis star all evening; at night the mosquitoes bite only him while everyone else sleeps under the net.",
  cast={"achan": ACHAN, "appu": BOY, "amma": AMMA},
  hook="അച്ഛന്റെ പുതിയ ആയുധം!",
  lines=["അച്ഛൻ ഒരു പുതിയ ആയുധം വാങ്ങി വന്നു. കൊതുക് ബാറ്റ്!",
         "ഇനി ഈ വീട്ടിൽ ഒരു കൊതുകും ജീവനോടെ ഉണ്ടാവില്ല! അച്ഛൻ പ്രഖ്യാപിച്ചു.",
         "വൈകുന്നേരം മുഴുവൻ ടെന്നീസ് സ്റ്റാറിനെ പോലെ പ്രാക്ടീസ്! ടപ്പ് ടപ്പ്!",
         "രാത്രി അമ്മയും അപ്പുവും കൊതുകുവലയ്ക്കുള്ളിൽ സുഖമായി ഉറങ്ങി.",
         "കൊതുകുകൾ എല്ലാം കൂടി അച്ഛനെ മാത്രം കടിച്ചു. ചാമ്പ്യൻ രാത്രി മുഴുവൻ ഉറങ്ങിയില്ല!"],
  scenes=[S("living_room", [C("achan", .45, "arms_up", "happy", anim="bounce")], [P("mosquito_bat", x=.72, y=.38, s=.7, anim="float")], ["sparkle:achan"], "punch"),
          S("living_room", [C("achan", .5, "point", "angry", look="right"), C("appu", .18, "stand", "shock", flip=True)], [P("mosquito_bat", hold="achan", s=.55, at=.6)], ["exclaim:achan"], speaker="achan"),
          S("living_room", [C("achan", .5, "hold", "happy", anim="jump")], [P("mosquito_bat", hold="achan", s=.6, at=.6, anim="shake")], ["lines"], "shake"),
          S("bedroom", [C("amma", .55, "stand", "sleep", anim="nod"), C("appu", .8, "stand", "sleep", anim="nod")], [], ["zzz:appu"], "zoom_in", "night"),
          S("living_room", [C("achan", .45, "shock", "sad", anim="tremble")], [P("mosquito_bat", x=.8, y=.7, s=.6)], ["sweat:achan", "exclaim:achan"], "punch", "night", speaker=None)],
  question="നിങ്ങളുടെ വീട്ടിലെ കൊതുക് ബാറ്റ് ചാമ്പ്യൻ ആരാ? 🦟👇",
  caption="കൊതുക് ബാറ്റുമായി അച്ഛന്റെ യുദ്ധം… പക്ഷേ ജയിച്ചത് കൊതുകുകൾ! 🦟😂",
  tags=["#mosquito", "#achan", "#keralahome"]),
 # ------------------------------------------------------------------ 20 Dec
 dict(at="2026-12-20T19:00", title_en="The Jam Bottle Secret", title_ml="ജാം കുപ്പിയിലെ രഹസ്യം", emoji="🫙",
  premise="Appu finds a jam bottle in the kitchen and plans a secret feast; it holds Amma's homemade pickle, which is even better.",
  cast={"appu": BOY, "amma": AMMA},
  hook="ജാം കുപ്പി! ആരും കാണുന്നില്ല!",
  lines=["അടുക്കളയിലെ മുകളിലെ തട്ടിൽ ഒരു ജാം കുപ്പി! അപ്പുവിന്റെ കണ്ണ് തിളങ്ങി!",
         "അമ്മ കുളിക്കാൻ പോയ തക്കം നോക്കി അപ്പു കസേര വലിച്ചു കയറി.",
         "ഒരു സ്പൂൺ നിറയെ എടുത്തു വായിലിട്ടു…",
         "അയ്യോ! എരിവ്! ഇത് ജാം അല്ല, അമ്മയുടെ മാങ്ങാ അച്ചാർ!",
         "അമ്മ വന്നു ചിരിച്ചു. ജാം കുപ്പിയിൽ ജാം ഇരിക്കുന്ന മലയാളി വീട് ഉണ്ടോ മോനേ?"],
  scenes=[S("kitchen", [C("appu", .4, "point", "happy", anim="bounce")], [P("jar", x=.72, y=.32, s=.6, label="#e74c3c")], ["hearts:appu"], "punch"),
          S("kitchen", [C("appu", .45, "sneak", "sly", anim="tiptoe")], [P("chair", x=.45, y=.82, s=1.0), P("jar", x=.72, y=.32, s=.6, label="#e74c3c")], []),
          S("kitchen", [C("appu", .45, "hold", "happy")], [P("jar", hold="appu", s=.5, at=.5, label="#e74c3c")], ["sparkle:appu"]),
          S("kitchen", [C("appu", .45, "shock", "shock", anim="jump")], [P("jar", x=.75, y=.6, s=.6, label="#e74c3c", anim="shake")], ["exclaim:appu", "sweat:appu", "lines"], "shake", speaker="appu"),
          S("kitchen", [C("amma", .7, "hips", "happy", look="left"), C("appu", .3, "stand", "sad", flip=True)], [P("jar", hold="amma", s=.5, at=.55, label="#e74c3c")], ["sweat:appu"], "punch", speaker="amma")],
  question="നിങ്ങളുടെ വീട്ടിലെ ജാം കുപ്പിയിൽ ഇപ്പോൾ എന്താണ്? 🫙👇",
  caption="ജാം കുപ്പി കണ്ടാൽ ജാം ആണെന്ന് വിചാരിക്കരുത്… മലയാളി വീട്ടിലെ ഏറ്റവും വലിയ ചതി! 🫙😂",
  tags=["#pickle", "#keralakitchen", "#middleclass"]),
 dict(at="2026-12-20T21:30", title_en="Grandpa's Radio Match", title_ml="അപ്പൂപ്പന്റെ റേഡിയോ മാച്ച്", emoji="📻",
  premise="Grandpa follows the cricket on his radio, shouting at every ball; the whole street gathers, and in the end the commentator says it was a replay of yesterday's match.",
  cast={"appooppan": {"type": "grandpa", "shirt": "#f5f6fa", "lower": "mundu"}, "appu": BOY, "neighbour": {"type": "man", "shirt": "#16a085", "lower": "checked"}},
  hook="റേഡിയോയിൽ ലാസ്റ്റ് ഓവർ!",
  lines=["അപ്പൂപ്പന്റെ റേഡിയോയിൽ ക്രിക്കറ്റ് കമന്ററി! ലാസ്റ്റ് ഓവർ!",
         "ഓരോ ബോളിനും അപ്പൂപ്പൻ ചാടി എഴുന്നേൽക്കും. ഫോർ! ഔട്ട് അല്ല!",
         "ശബ്ദം കേട്ട് വഴിയിലൂടെ പോയവരെല്ലാം ഉമ്മറത്ത് വന്നു നിന്നു!",
         "ലാസ്റ്റ് ബോൾ! സിക്സർ! നമ്മൾ ജയിച്ചു! എല്ലാവരും തുള്ളിച്ചാടി!",
         "അപ്പോൾ കമന്റേറ്റർ പറഞ്ഞു, ഇത് ഇന്നലത്തെ മത്സരത്തിന്റെ പുനഃസംപ്രേഷണം ആയിരുന്നു!"],
  scenes=[S("veranda", [C("appooppan", .45, "hold", "shock", anim="tremble"), C("appu", .8, "stand", "happy", look="left")], [P("radio", hold="appooppan", s=.6, at=.5)], ["exclaim:appooppan"], "punch"),
          S("veranda", [C("appooppan", .45, "arms_up", "happy", anim="jump")], [P("radio", x=.78, y=.7, s=.7)], ["lines"], "shake", speaker="appooppan"),
          S("veranda", [C("appooppan", .3, "hold", "happy"), C("neighbour", .65, "stand", "happy", look="left"), C("appu", .88, "stand", "happy", look="left")], [P("radio", hold="appooppan", s=.55, at=.5)], ["sparkle"]),
          S("veranda", [C("appooppan", .25, "arms_up", "happy", anim="jump"), C("neighbour", .55, "arms_up", "happy", anim="jump"), C("appu", .82, "arms_up", "happy", anim="jump")], [], ["sparkle", "exclaim:appooppan"], "shake"),
          S("veranda", [C("appooppan", .3, "shrug", "shock"), C("neighbour", .65, "stand", "shock", look="left")], [P("radio", x=.5, y=.62, s=.7, anim="float")], ["question:appooppan"], "punch", speaker=None)],
  question="റേഡിയോയിൽ ക്രിക്കറ്റ് കമന്ററി കേട്ടിരുന്ന ഓർമ്മയുണ്ടോ? 📻👇",
  caption="അപ്പൂപ്പന്റെ റേഡിയോ മാച്ച്… ഉമ്മറം മുഴുവൻ ആൾക്കൂട്ടം! പക്ഷേ ലാസ്റ്റ് ട്വിസ്റ്റ്! 📻😂",
  tags=["#cricket", "#radio", "#nostalgia"]),
]


def build(r: dict) -> dict:
    jid = r["at"].replace("-", "").replace("T", "-").replace(":", "")
    scenes = []
    for i, (line, spec) in enumerate(zip(r["lines"], r["scenes"])):
        scenes.append({"id": f"S{i + 1}", "purpose": ["hook", "setup", "build", "reveal", "twist"][i],
                       "line_ml": line, "cartoon": spec, "image_prompt": "", "video_prompt": ""})
    tags = list(dict.fromkeys(r["tags"] + ["#malayalam", "#malayalamcomedy", "#malayalamcartoon", "#kerala",
                                           "#nostalgia", "#nattilekadhakal"]))
    yt_title = f"{r['title_ml']} {r['emoji']} {r['title_en']} | Malayalam Animated Comedy Story #shorts"
    caption_full = (f"{r['title_ml']} {r['emoji']} {r['title_en']}\n\n{r['caption']}\n\n👉 {r['question']}\n"
                    f"{FOLLOW}\n{AI}\n\n{' '.join(tags)} #reels")
    yt_description = (f"{r['caption']}\n\n{r['premise']}\n\n👉 {r['question']}\n\n{BRAND.subscribe_line}\n{AI}\n\n"
                      f"{' '.join(tags)} #shorts")
    return {
        "job_id": jid, "stage": "script_ok", "publish_at": r["at"] + ":00+05:30",
        "story": {"format": "cartoon", "title_en": r["title_en"], "title_ml": r["title_ml"],
                  "premise": r["premise"], "cast": r["cast"]},
        "script": {"hook_text": r["hook"], "scenes": scenes, "yt_title": f"{r['title_ml']} {r['emoji']}",
                   "yt_full_title": yt_title[:100], "caption_ml": r["caption"], "question_ml": r["question"],
                   "hashtags": tags, "tags": [t.lstrip("#") for t in tags], "caption_full": caption_full,
                   "yt_description": yt_description},
        "voice": {}, "clips": [], "final": "", "published": {}, "checks": [], "blocked": "",
        "log": [f"{r['at']} cartoon job written by hand (old zero-credit format)"],
    }


if __name__ == "__main__":
    force = "--force" in sys.argv
    for r in REELS:
        job = build(r)
        p = ROOT / "jobs" / job["job_id"] / "job.json"
        if p.exists() and not force:
            old = json.loads(p.read_text())
            if old.get("story", {}).get("format") != "cartoon":
                print("replacing planned Flow job", job["job_id"], old.get("story", {}).get("title_en"))
            else:
                print("exists, skipping", job["job_id"]); continue
        if p.exists():
            old = json.loads(p.read_text())
            if old.get("story", {}).get("format") == "cartoon" and old.get("voice"):
                job["voice"], job["stage"] = old["voice"], old["stage"]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(job, ensure_ascii=False, indent=2))
        print("wrote", job["job_id"], job["story"]["title_en"])
