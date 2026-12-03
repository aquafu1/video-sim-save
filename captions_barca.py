segs=[(0.1,2.88,"We could debate Messi versus Ronaldo forever."),(3.6,4.58,"But their greatest teams?"),(5.0,8.46,"Messi's 2011 Barça or Ronaldo's 2017 Madrid?"),(9.16,12.22,"Barça went 30 wins, 6 draws, 2 losses."),(12.58,12.98,"Madrid?"),(13.28,14.82,"29, 6 and 3."),(15.26,16.94,"96 points to 93."),(17.46,18.34,"Madrid scored more."),(18.66,20.38,"106 goals to 95."),(20.9,22.64,"But Barça only let in 21."),(23.08,24.5,"Madrid conceded 41."),(24.94,27.16,"And Messi dropped 53 that season."),(27.52,28.02,"Ronaldo?"),(28.34,28.8,"42."),(29.3,31.82,"So we simulated it 1,000 times."),(32.28,32.84,"It was tight."),(33.38,38.16,"397 games were decided by one goal, and 202 ended in a draw."),(38.58,41.5,"But Barça won by three or more 103 times."),(41.86,43.4,"The most common score was 2-1."),(43.88,45.76,"Biggest Barça win? 7-0."),(46.06,47.88,"Biggest Madrid win? 6-1."),(48.32,50.74,"We also played it as a two-legged Champions League tie."),(51.14,53.56,"Barça went through 262 times."),(53.86,54.22,"Madrid?"),(54.5,55.28,"170."),(55.7,56.1,"The winner?"),(56.38,57.42,"Messi's Barça!"),(57.76,60.2,"470 wins to 328."),(60.74,61.9,"Messi or Ronaldo?"),(62.58,63.2,"Comment below.")]
def ts(t):
    h=int(t//3600);m=int(t%3600//60);s=t%60
    return f"{h}:{m:02d}:{s:05.2f}"
out=["[Script Info]","ScriptType: v4.00+","PlayResX: 1080","PlayResY: 1920","","[V4+ Styles]",
"Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
"Style: C,Liberation Sans Narrow,92,&H00FFFFFF,&H00FFFFFF,&H00141418,&H00141418,1,0,0,0,100,100,1,0,3,14,0,8,60,60,150,1",
"","[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
for i,(s,e,t) in enumerate(segs):
    w=t.upper().split(); chunks=[]; 
    while w:
        n=3 if len(w)>4 else len(w)
        if len(w)==4: n=2
        chunks.append(" ".join(w[:n])); w=w[n:]
    tot=sum(len(c)+2 for c in chunks); cur=s
    nxt=segs[i+1][0] if i+1<len(segs) else e+0.8
    for j,c in enumerate(chunks):
        d=(e-s)*(len(c)+2)/tot
        end=cur+d if j<len(chunks)-1 else min(nxt,e+0.4)
        out.append(f"Dialogue: 0,{ts(cur)},{ts(end)},C,,0,0,0,,{c}")
        cur+=d
open("caps.ass","w").write("\n".join(out)+"\n")
