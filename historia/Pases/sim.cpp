#include <cstdlib>
#include <mujoco/mujoco.h>
#include <cmath>
#include <iostream>
#include <fstream>
#include <algorithm>
using namespace std;
double ease(double t){
 t=clamp(t,0.,1.);
 return t*t*(3-2*t);
}
int main(int argc,char** argv){
 char err[1024];
 auto m=mj_loadXML("pitch.xml",nullptr,err,sizeof(err));
 if(!m){cerr<<err;return 1;}
 auto d=mj_makeData(m);
 ofstream file("motion.csv");
 double start[]={.42,-10};
 bool touching[2]={};
 double depth=0;
 int hits[2]={};
 int ids[]={mj_name2id(m,mjOBJ_GEOM,"toe0"),mj_name2id(m,mjOBJ_GEOM,"toe1")};
 int ball=mj_name2id(m,mjOBJ_GEOM,"leather");
 for(int frame=0;frame<20000;frame++){
  auto q=d->qpos;
  double t=d->time;
  if(frame%10==0){
   file<<t;
   for(int j=0;j<13;j++)file<<','<<q[j];
   file<<'\n';
  }
  for(int i=0;i<2;i++){
   double dir=i?-1:1, dist=3+dir*q[0], approach=-dir*d->qvel[0];
   if(t-start[i]>.8 && approach>.3 && dist<.3+(argc>1?atof(argv[1]):.172)*approach)start[i]=t;
   double a=t-start[i];
   double swing=ease(a/.224)-ease((a-.30)/.42);
   double wind=ease((a+.4)/.37)-ease(a/.20);
   double hip=-.05+.69*swing-.12*wind;
   double knee=.17-.12*swing+.54*wind;
   d->ctrl[3*i]=hip;
   d->ctrl[3*i+1]=knee;
   d->ctrl[3*i+2]=clamp(q[8+3*i]-q[7+3*i]+(argc>2?atof(argv[2]):.07),-.6,.45);
  }
  mj_step(m,d);
  for(int i=0;i<2;i++){
   bool now=false;
   for(int j=0;j<d->ncon;j++){
    auto g=d->contact[j].geom;
    if((g[0]==ids[i]&&g[1]==ball)||(g[1]==ids[i]&&g[0]==ball)){now=true;depth=max(depth,-d->contact[j].dist);}
   }
   if(!touching[i]&&now){hits[i]++;cout<<"impact "<<i<<" "<<t<<" x="<<q[0]<<'\n';}
   touching[i]=now;
  }
  if(frame%500==0)cout<<t<<" x="<<q[0]<<" y="<<q[1]<<" z="<<q[2]<<" vx="<<d->qvel[0]<<'\n';
 }
 cout<<"Max boot-ball overlap (mm): "<<depth*1000<<"\n";
 mj_deleteData(d);mj_deleteModel(m);
 return (hits[0]&&hits[1])?0:2;
}
