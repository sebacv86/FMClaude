from pathlib import Path
import csv, math
samples = [list(map(float,row)) for row in csv.reader(open("motion.csv"))]
assert len(samples)==2000 and all(len(row)==14 and all(map(math.isfinite,row)) for row in samples)
events = [line.split() for line in Path("contacts.log").read_text().splitlines() if line.startswith("impact ")]
assert len(events)>=6
assert all(abs(row[1]+2.65)<1e-5 for row in samples if row[0]<float(events[0][2]))
for i,(_,side,time,_) in enumerate(events):
    assert int(side)==i%2
    k=round(float(time)*200)
    sign=1 if side=='0' else -1
    incoming=sign*(samples[k-1][1]-samples[k-11][1])/.05
    outgoing=sign*(samples[k+11][1]-samples[k+1][1])/.05
    assert incoming<=0 and outgoing>1
    print(time, side, round(incoming,2), round(outgoing,2))
