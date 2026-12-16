"""Corpus synthetique de commandes : <user>demande<karl><actions>reponse<end>.
make(rng, heldout) tire un exemple ; ~10 % des formulations (hash) sont reservees au test et jamais vues a l'entrainement."""
import random, re, sys, zlib
COLORS = "red green blue yellow cyan magenta white".split()
SHAPES = "star circle square triangle heart".split()
NUM = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen".split()
LED1 = ["LD{i}", "LD{i}", "LD{i}", "led {i}", "LED {i}", "LED{i}", "ld {i}", "the led {i}", "led number {i}", "light {i}", "the light number {i}", "led {w}", "light {w}"]
ALL = ["all the leds", "all leds", "every led", "all the lights", "all of the lights", "every light", "the leds", "all LEDs"]
ON = ["turn on {x}", "turn {x} on", "switch on {x}", "switch {x} on", "light up {x}", "enable {x}", "activate {x}", "put {x} on", "power on {x}", "set {x} on", "set {x} to on", "{x} on", "i want {x} on", "make {x} shine", "make {x} glow", "i need {x} to be on", "illuminate {x}", "start {x}"]
OFF = ["turn off {x}", "turn {x} off", "switch off {x}", "switch {x} off", "disable {x}", "deactivate {x}", "put {x} off", "power off {x}", "set {x} off", "set {x} to off", "{x} off", "i want {x} off", "shut off {x}", "shut {x} off", "kill {x}", "i need {x} to be off", "stop {x}", "put out {x}"]
TOG = ["toggle {x}", "flip {x}", "invert {x}", "change the state of {x}", "switch the state of {x}", "toggle the state of {x}"]
SHOW = ["show {x}", "draw {x}", "display {x}", "show me {x}", "draw me {x}", "put {x}", "i want to see {x}", "can i see {x}", "make {x}", "paint {x}", "print {x}", "give me {x}", "i would like {x}", "let me see {x}"]
WHERE = ["", "", "", " on the screen", " on the vga", " on the VGA", " on screen", " on the monitor", " on the display", " on vga"]
CLR = ["clear the screen", "clear the vga", "erase the screen", "clear the display", "clean the screen", "remove the {s}", "hide the {s}", "erase the {s}", "delete the {s}", "wipe the screen", "make the screen black", "empty the screen", "nothing on the screen", "clear the monitor", "clear screen"]
SEG = ["show {n} on the seven segment", "display {n} on the 7 segment", "write {n} on the seven segment display", "show the number {n}", "display the number {n}", "put {n} on the 7 segment display", "write the number {n}", "print the number {n}", "set the 7 segment to {n}", "show number {n}", "count to {n}"]
SEGOFF = ["clear the 7 segment", "turn off the 7 segment", "turn off the seven segment display", "clear the number", "hide the number", "erase the number", "remove the number", "switch off the seven segment"]
CHAT = [(["who are you", "what is your name", "what are you", "tell me about yourself", "introduce yourself", "what's your name"],
         ["I am Karl, a tiny language model living in an FPGA.", "My name is Karl. I live in a small FPGA board.", "I am Karl. I am very small, but I can help you!"]),
        (["hello", "hi", "hey", "hello karl", "hi karl", "hey karl", "good morning", "good evening", "hi there"],
         ["Hello! What can I do for you?", "Hi! Do you want to see a star?", "Hello, friend! How can I help you?"]),
        (["how are you", "how are you doing", "are you ok", "how do you feel", "how is it going"],
         ["I am happy today! And you?", "I feel great. My clock is ticking well!", "I am fine, thank you!"]),
        (["thank you", "thanks", "thanks karl", "thank you karl", "good job", "well done", "you are great", "nice work"],
         ["You are welcome!", "I am happy to help!", "Thank you, friend!"]),
        (["bye", "goodbye", "good night", "see you", "bye karl", "see you later"],
         ["Goodbye! See you soon.", "Bye! Come back soon.", "Good night, friend!"]),
        (["help", "what can you do", "how can you help me", "what do you know", "what can i ask you", "help me"],
         ["I can turn LEDs on and off, draw shapes on the screen, show numbers and tell stories.", "Ask me to light a LED, draw a star, show a number or tell a story!"]),
        (["where do you live", "where are you", "what board are you on", "what is your home"],
         ["I live in a Basys 3 board.", "I live inside a small FPGA. It is cozy here!"])]
UNK = ["open the door", "play some music", "what is the weather", "send an email", "turn on the tv", "call my mom", "what time is it", "buy some milk", "take a picture", "start the car", "order a pizza",
       "close the window", "play a song", "what is the capital of france", "drive to the park", "make some coffee", "cook dinner", "search the internet", "turn on the oven", "turn off the radio", "open a file",
       "show me a video", "draw a dog", "draw a house", "show a cat on the screen", "turn on the fan", "display a tree", "draw a car", "turn on led 20", "turn on LD16", "turn off LD42", "switch on led 99", "draw a purple star", "show an orange circle"]
SORRY = ["Sorry, I can not do that.", "I do not know how to do that.", "Sorry, I am too small to do that."]
# Interrupteurs : Karl emet <SW_READ>, la carte insere <nX>... (ceux qui sont leves) puis <SW_END>, Karl repond.
SWLIST = ["which switches are on", "which switches are up", "read the switches", "show me the switches", "what is the state of the switches", "list the switches", "which switch is on", "which switch is up", "what switches are on", "check the switches", "tell me the state of the switches", "are any switches on", "switch state", "switches"]
SWONE = ["is {x} on", "is {x} up", "is {x} down", "is {x} off", "what is the state of {x}", "read {x}", "check {x}", "state of {x}", "tell me the state of {x}", "is {x} on or off", "look at {x}", "what about {x}"]
SWCOUNT = ["how many switches are on", "how many switches are up", "count the switches", "count the switches that are on", "how many switches"]
SWN = ["SW{i}", "SW{i}", "switch {i}", "switch {i}", "switch number {i}", "sw {i}", "the switch {i}", "switch {w}"]
# Timer : <EVERY> chiffres de la periode en secondes, puis l'action a repeter ; la carte la rejoue seule.
INC = ["increment the leds {p}", "{p} increment the leds", "add 1 to the leds {p}", "{p} add 1 to the leds", "add one to the leds {p}", "{p} add one to the led value", "count up on the leds {p}", "make the leds count up {p}", "increase the leds by 1 {p}", "{p} increase the led value by one", "count on the leds {p}", "{p} count up", "increment the led bus {p}", "{p} increment the value on the leds", "increment the value of the leds by 1 {p}", "use the leds as a counter {p}"]
DEC = ["decrement the leds {p}", "{p} decrement the leds", "subtract 1 from the leds {p}", "count down on the leds {p}", "make the leds count down {p}", "{p} decrease the led value by one", "decrease the leds by 1 {p}", "{p} count down"]
BLINK = ["blink {x} {p}", "{p} blink {x}", "make {x} blink {p}", "toggle {x} {p}", "{p} toggle {x}", "flash {x} {p}", "make {x} flash {p}", "{p} flip {x}", "{p} invert {x}"]
STOP = ["stop", "stop the timer", "stop counting", "stop blinking", "cancel the timer", "stop it", "stop the counter", "stop that", "stop the blinking", "end the timer", "disable the timer", "no more blinking", "kill the timer", "turn off the timer", "stop everything"]
PRE = [""] * 8 + ["please ", "can you ", "could you ", "karl, ", "hey karl, ", "now ", "ok, ", "can you please ", "would you ", "hi karl, "]
POST = [""] * 8 + [" please", ", please", " now", " for me", " karl", ", thanks"]

def _typo(r, s):
    if len(s) < 8: return s
    i = r.randrange(1, len(s) - 1)
    if not (s[i].isalpha() and s[i-1].isalpha() and s[i+1].isalpha()) or s[i-1:i+2].lower() in ("led",): return s
    return r.choice([s[:i] + s[i+1:], s[:i] + s[i] + s[i:], s[:i] + s[i+1] + s[i] + s[i+2:]])

def _one(r):
    """-> (demande, formulation, actions, reponse)"""
    k = r.choices(["led", "ledall", "show", "clr", "seg", "segoff", "chat", "unk", "sw", "timer"], [29, 7, 20, 4, 8, 3, 8, 6, 13, 14])[0]
    if k in ("led", "ledall"):
        op, T = r.choice([("ON", ON), ("ON", ON), ("OFF", OFF), ("OFF", OFF), ("TOGGLE", TOG)]); t = r.choice(T)
        if k == "ledall": x, a, name, many = r.choice(ALL), "<ALL>", "All the LEDs", True
        else:
            n = r.choices([1, 2, 3], [80, 15, 5])[0]; ids = r.sample(range(16), n); f = r.choice(LED1)
            p = [f.format(i=i, w=NUM[i]) for i in ids]; x = p[0] if n == 1 else ", ".join(p[:-1]) + " and " + p[-1]
            a, many = "".join(f"<n{i}>" for i in ids), n > 1
            q = [f"LD{i}" for i in ids]; name = q[0] if n == 1 else ", ".join(q[:-1]) + " and " + q[-1]
        be = "are" if many else "is"
        rep = {"ON": [f"{name} {be} on.", f"Done! {name} {be} now on.", f"Ok, {name} {be} shining!"],
               "OFF": [f"{name} {be} off.", f"Done! {name} {be} now off.", f"Ok, {name} {be} dark now."],
               "TOGGLE": [f"{name} changed.", f"Done! {name} {'have' if many else 'has'} changed."]}[op]
        return t.format(x=x), t, f"<LED_{op}>{a}", r.choice(rep)
    if k == "show":
        s, t, w = r.choice(SHAPES), r.choice(SHOW), r.choice(WHERE); c = r.choice(COLORS + ["", "", "", "", ""])
        cc = c or {"star": "yellow", "circle": "blue", "square": "green", "triangle": "cyan", "heart": "red"}[s]
        x = " ".join(filter(None, [r.choice(["a", "a", "a", "the", "one"]), r.choice(["", "", "", "big", "nice", "pretty"]), c, s]))
        return t.format(x=x) + w, t, f"<VGA_SHOW><{s}><{cc}>", r.choice([f"Here is a {cc} {s}!", f"Look, a {cc} {s}!", f"Done! I drew a {cc} {s}."])
    if k == "clr":
        t = r.choice(CLR); return t.format(s=r.choice(SHAPES)), t, "<VGA_CLEAR>", r.choice(["The screen is empty.", "Done! The screen is clear."])
    if k == "seg":
        n = str(r.randrange(10 ** r.randint(1, 4))); t = r.choice(SEG)
        return t.format(n=n), t, "<SEG>" + "".join(f"<n{d}>" for d in n), r.choice([f"Here is {n}.", f"The number is {n}.", f"Done! You can see {n}."])
    if k == "segoff":
        t = r.choice(SEGOFF); return t, t, "<SEG_OFF>", r.choice(["The number is gone.", "Done! No more number."])
    if k == "chat":
        q, rep = r.choice(CHAT); t = r.choice(q); return t, t, "", r.choice(rep)
    if k == "sw":
        up = sorted(r.sample(range(16), r.choices([0, 1, 2, 3, 4, r.randint(5, 16)], [12, 24, 22, 16, 12, 14])[0]))
        a = "<SW_READ>" + "".join(f"<n{i}>" for i in up) + "<SW_END>"; u = r.random()
        if u < .5:
            i = r.choice(up) if up and r.random() < .5 else r.randrange(16); t = r.choice(SWONE); on = i in up
            ask = re.search(r"(on|up|down|off)$", t) if t.startswith("is") and " or " not in t else None
            yes = "" if not ask else ("Yes, " if (ask[1] in ("on", "up")) == on else "No, ")
            return t.format(x=r.choice(SWN).format(i=i, w=NUM[i])), t, a, f"{yes}SW{i} is {'up' if on else 'down'}."
        if u < .65:
            t = r.choice(SWCOUNT); return t, t, a, f"{len(up)} switch{' is' if len(up) == 1 else 'es are'} up."
        t = r.choice(SWLIST); q = [f"SW{i}" for i in up]
        return t, t, a, "No switch is up." if not up else "All the switches are up." if len(up) == 16 else (q[0] if len(q) == 1 else ", ".join(q[:-1]) + " and " + q[-1]) + (" is" if len(q) == 1 else " are") + " up."
    if k == "timer":
        u = r.random()
        if u < .2: t = r.choice(STOP); return t, t, "<STOP>", r.choice(["Ok, I stopped the timer.", "Done! The timer is off."])
        s = r.choices([1, r.randint(2, 10), r.randint(11, 59), 60], [40, 38, 17, 5])[0]
        if s == 1: p, e = r.choice(["every second", "every second", "every second", "each second", "every 1 second", "every one second", "once per second", "once a second"]), "every second"
        elif s == 60: p, e = r.choice(["every minute", "every 60 seconds", "once a minute"]), "every 60 seconds"
        else: p, e = r.choice(["every {} seconds", "every {} seconds", "each {} seconds", "every {} sec", "every {}s"]).format(NUM[s] if s < 16 and r.random() < .25 else s), f"every {s} seconds"
        a = "<EVERY>" + "".join(f"<n{d}>" for d in str(s))
        if u < .5: t = r.choice(INC); return t.format(p=p), t, a + "<LED_INC>", r.choice([f"Ok, the LEDs count up {e}.", f"Done! I add 1 {e}."])
        if u < .6: t = r.choice(DEC); return t.format(p=p), t, a + "<LED_DEC>", r.choice([f"Ok, the LEDs count down {e}.", f"Done! I subtract 1 {e}."])
        t = r.choice(BLINK)
        if r.random() < .25: x, b, nm = r.choice(ALL), "<ALL>", "All the LEDs blink"
        else:
            i = r.randrange(16); x, b, nm = r.choice(LED1).format(i=i, w=NUM[i]), f"<n{i}>", f"LD{i} blinks"
        if r.random() < .15: p, e, a, t = "", "every second", "<EVERY><n1>", r.choice(["blink {x}", "make {x} blink", "flash {x}", "make {x} flash"])   # periode par defaut
        return t.format(x=x, p=p).strip(), t, a + "<LED_TOGGLE>" + b, r.choice([f"Ok, {nm} {e}.", f"Done! {nm} {e}."])
    t = r.choice(UNK); return t, t, "", r.choice(SORRY)

def make(r, heldout=False):
    while True:
        q, t, act, rep = _one(r); pre, post = r.choice(PRE), r.choice(POST)
        if not act and t not in UNK or "<SW" in act and re.match("which|what|is|are|how", t): pre = post = ""   # pas de "would you" devant une question
# Test = combinaisons politesse + formulation jamais vues. Sans politesse possible, la formulation doit rester
        # dans l'entrainement : on reserve alors des questions exactes (interrupteurs) ou rien (conversation).
        key = pre + t + post if pre or post or (act and "<SW" not in act) or t in UNK else q if act else None
        if t in STOP and not (pre or post):      # « stop » seul doit etre appris
            if heldout: continue
            key = None
        if key is not None and (zlib.crc32(key.encode()) % 10 == 0) != heldout: continue
        q = pre + q + post; u = r.random()
        q = q.lower() if u < .25 else q.upper() if u < .28 else q[0].upper() + q[1:] if u < .75 else q
        if r.random() < .08: q = _typo(r, q)
        q += r.choice(["", "", ".", "!"]) if not re.match(r"(?i)(can|could|who|what|how|where|would|are)\b", q) else r.choice(["?", "?", ""])
        return q, act, rep

if __name__ == "__main__":
    r = random.Random(0)
    for i in range(14): print(*make(r, i > 10), sep="  |  ")
    tr = {make(r)[0] for _ in range(200000)}; print(len(tr), "demandes distinctes sur 200000")
