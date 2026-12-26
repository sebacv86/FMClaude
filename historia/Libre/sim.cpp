#include <mujoco/mujoco.h>
#include <algorithm>
#include <fstream>
#include <iostream>
#include <cstdlib>
#include <cmath>
using namespace std;
double plan[1000][71];
int main(int argc,char**argv){
 ifstream ref("plan.txt");for(auto& r:plan)for(auto& a:r)if(!(ref>>a))return 1;
 char error[1024]; auto m=mj_loadXML("pitch.xml",nullptr,error,sizeof(error));
 if(!m){cerr<<error;return 1;}
 auto d=mj_makeData(m);
 double delay=argc>1?atof(argv[1]):.84;
 for(int i=0;i<2;i++){
  auto q=d->qpos+7+26*i;
  for(int j=0;j<3;j++)q[j]+=(j==2||!i?1:-1)*plan[0][j];
  copy_n(plan[0]+7,19,q+7);
 }
 mj_forward(m,d);
 double depth=0;
 ofstream file("motion.csv");
 int ball=mj_name2id(m,mjOBJ_GEOM,"ball");
 bool hit=false;
 for(int step=0;step<=11000;step++){
  double t=d->time;
  if(step%10==0){
   file<<t;
   for(int b=1;b<m->nbody;b++){
    for(int j=0;j<3;j++)file<<','<<d->xpos[3*b+j];
    for(int j=0;j<4;j++)file<<','<<d->xquat[4*b+j];
   }
   file<<'\n';
  }
  if(step%400==0)printf("%.2f ball %.3f %.3f %.3f v%.2f ",t,d->qpos[0],d->qpos[1],d->qpos[2],d->qvel[0]);
  for(int i=0;i<2;i++){
   auto q=d->qpos+7+26*i;auto v=d->qvel+6+25*i;
   double u=clamp((t-i*delay)*200,0.,998.999);
   int k=u; double r[71];
   for(int j=0;j<71;j++)r[j]=lerp(plan[k][j],plan[k+1][j],u-k);
   double dir=i?-1:1;
   double ex=q[0]*dir+2.6-r[0],ey=q[1]*dir-.095-r[1];
   double fx=1850*ex+480*(v[0]*dir-r[26]);
   double fy=1850*ey+480*(v[1]*dir-r[27]);
   if(step%400==0)printf(" | %.3f %.3f z%.3f",ex,ey,q[2]);
   for(int j=0;j<19;j++){
    int l=j%5;
    double kp=j<10?(l<3?4200:1750):(j<12?3000:450);
    double kd=j<10?(l<3?110:21):(j<12?120:14);
    double tau=r[51+j]+kp*(r[7+j]-q[7+j])+kd*(r[32+j]-v[6+j]);
    if(j<10 && l>=3)tau+=(j<5?r[70]:1-r[70])*(l==3?fx:-fy);
    double limit=j<10?(l<3?270:130):(j<12?180:70);
    d->qfrc_applied[6+25*i+6+j]=clamp(tau,-limit,limit);
   }
  }
  if(step%400==0)puts("");
  mj_step(m,d);
  bool touch=false;
  for(int j=0;j<d->ncon;j++){
   auto g=d->contact[j].geom;
   if((g[0]==ball||g[1]==ball)&&g[0]&&g[1]){
    touch=true;
    depth=max(depth,-d->contact[j].dist);
    if(!hit)printf("CONTACT %.4f %s\n",t,mj_id2name(m,mjOBJ_BODY,m->geom_bodyid[g[0]+g[1]-ball]));
   }
  }
  hit=touch;
 }
 printf("Peak boot overlap %.2f mm\n",depth*1000);
 mj_deleteData(d);mj_deleteModel(m);
}
