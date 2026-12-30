"""Consigne A / WP3 : retire un par un chaque arrondi sortant de Iv, plus des mutants propres. usage: rust_mutants.py <worktree> <out.json> [shard nshards]"""
import json,os,subprocess,sys,time,shutil,tempfile
W,OUT=sys.argv[1:3]; sh,ns=(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>3 else (0,1)
T=tempfile.mkdtemp(); shutil.copytree(W+"/rust",T+"/rust",ignore=shutil.ignore_patterns("target")); shutil.copytree(W+"/prereg",T+"/prereg")
F=T+"/rust/src/interval.rs"; src=open(F).read()
A="Self::new((self.lo + rhs.lo).next_down(), (self.hi + rhs.hi).next_up())"
S="Self::new((self.lo - rhs.hi).next_down(), (self.hi - rhs.lo).next_up())"
Q1="Self::new((self.lo * self.lo).next_down(), (self.hi * self.hi).next_up())"
Q2="Self::new((self.hi * self.hi).next_down(), (self.lo * self.lo).next_up())"
Q3="Self::new(0.0, (m * m).next_up())"
ML="let lo = p1.min(p2).min(p3).min(p4).next_down();"; MH="let hi = p1.max(p2).max(p3).max(p4).next_up();"
DL="let lo = q1.min(q2).min(q3).min(q4).next_down();"; DH="let hi = q1.max(q2).max(q3).max(q4).next_up();"
RL="self.lo.sqrt().next_down().max(0.0)"; RH="let hi = self.hi.sqrt().next_up();"
lo=lambda s:s.replace(".next_down()",""); hi=lambda s:s.replace(".next_up()","")
M=[("temoin sans mutation",A,A),("add.lo",A,lo(A)),("add.hi (R2)",A,hi(A)),("sub.lo",S,lo(S)),("sub.hi",S,hi(S)),("mul.lo",ML,lo(ML)),("mul.hi",MH,hi(MH)),("div.lo",DL,lo(DL)),("div.hi",DH,hi(DH)),
("sqr+.lo",Q1,lo(Q1)),("sqr+.hi",Q1,hi(Q1)),("sqr-.lo",Q2,lo(Q2)),("sqr-.hi",Q2,hi(Q2)),("sqr0.hi",Q3,hi(Q3)),("sqrt.lo",RL,lo(RL)),("sqrt.hi",RH,hi(RH)),
("propre: mul.lo oublie p2",ML,"let lo = p1.min(p3).min(p4).next_down();"),("propre: div.hi oublie q3",DH,"let hi = q1.max(q2).max(q4).next_up();"),
("propre: from_i64 sans elargissement","Self::new(x.next_down(), x.next_up())","Self::point(x)"),("propre: width sans next_up","(self.hi - self.lo).next_up()","(self.hi - self.lo)")]
res=[]
for i,(n,a,b) in enumerate(M):
    if i%ns!=sh: continue
    assert src.count(a)==1,(n,src.count(a)); open(F,"w").write(src.replace(a,b)); t=time.time()
    p=subprocess.run(["nice","-n","19","cargo","test","--release","--no-fail-fast","-j","1"],cwd=T+"/rust",capture_output=True,text=True)
    o=p.stdout+p.stderr; comp="could not compile" in o
    fails=sorted({l.split()[1] for l in o.splitlines() if l.startswith("test ") and l.endswith("FAILED")})
    res.append(dict(mutant=n,exit=p.returncode,compile_error=comp,verdict="ERREUR" if comp else ("TUE" if p.returncode else "SURVIT"),tests=fails,sec=round(time.time()-t,1)))
    print(json.dumps(res[-1],ensure_ascii=False),flush=True)
    if comp: print(o[-1500:])
json.dump(res,open(OUT,"w"),indent=1,ensure_ascii=False)
