#include <mujoco/mujoco.h>
#include <algorithm>
#include <fstream>
#include <iostream>
#include <cstdlib>
#include <cmath>
using namespace std;
double plan[1200][77];
int main(){
 ifstream ref("plan.txt");for(auto& r:plan)for(auto& a:r)if(!(ref>>a))return 1;
 char error[1024]; auto m=mj_loadXML("pitch.xml",nullptr,error,sizeof(error));
 if(!m){cerr<<error;return 1;}
 auto d=mj_makeData(m);
 double speed; ifstream("speed.txt")>>speed;
 d->qvel[1]=speed; d->qvel[3]=-speed/.11;
 copy_n(plan[0],28,d->qpos+7);
 ofstream log("support.csv");
 mj_forward(m,d);
 double depth=0;
 ofstream file("motion.csv");
 int ball=mj_name2id(m,mjOBJ_GEOM,"ball");
 bool hit=false;
 for(int step=0;step<=11000;step++){
  double t=d->time;
  if(d->qpos[9]<.7)break;
  if(step%10==0){
   file<<t;
   for(int b=1;b<m->nbody;b++){
    for(int j=0;j<3;j++)file<<','<<d->xpos[3*b+j];
    for(int j=0;j<4;j++)file<<','<<d->xquat[4*b+j];
   }
   file<<'\n';
  }
  if(step%400==0)printf("%.2f ball %.3f %.3f %.3f v%.2f ",t,d->qpos[0],d->qpos[1],d->qpos[2],d->qvel[0]);
  {
   auto q=d->qpos+7;auto v=d->qvel+6;
   double u=clamp(t*200,0.,1198.999);
   int k=u; double r[77];
   for(int j=0;j<77;j++)r[j]=lerp(plan[k][j],plan[k+1][j],u-k);
   double ex=q[0]-r[0],ey=q[1]-r[1];
   double fx=1850*ex+480*(v[0]-r[28]);
   double fy=1850*ey+480*(v[1]-r[29]);
   double angle=2*atan2(r[6],r[3]);
   if(step%400==0)printf(" | %.3f %.3f z%.3f yaw%.3f",ex,ey,q[2],2*atan2(q[6],q[3])-angle);
   for(int j=0;j<21;j++){
    int l=j%6;
    double kp=j<12?(l<4?4200:1750):(j<14?3000:450);
    double kd=j<12?(l<4?110:21):(j<14?120:14);
    double tau=r[55+j]+kp*(r[7+j]-q[7+j])+kd*(r[34+j]-v[6+j]);
    double a=angle+r[j<6?7:13];
    if(j<12 && l>=4)tau+=(j<6?r[76]:1-r[76])*(l==4?fx*cos(a)+fy*sin(a):fx*sin(a)-fy*cos(a));
    double w=j<6?r[76]:1-r[76];
    double pitch=2*(q[3]*q[5]-q[6]*q[4]);
    double roll=2*(q[3]*q[4]+q[6]*q[5]);
    if(j<12 && (l==2||l==1)) tau+=(-(1-w)*5400)*((l==2?pitch:roll));
    if(j<12 && l==0)tau-=(1-w)*5000*(2*atan2(q[6],q[3])-angle+.008*(v[5]-r[33]));
    double limit=j<12?(l<4?290:130):(j<14?180:70);
    d->qfrc_applied[12+j]=clamp(tau,-limit,limit);
   }
  }
  if(step%400==0)puts("");
  mj_step(m,d);
  bool touch=false;int ground=0;
  for(int j=0;j<d->ncon;j++){
   auto g=d->contact[j].geom;
   if(g[0]==0 && g[1]!=ball)ground++;
   if((g[0]==ball||g[1]==ball)&&g[0]&&g[1]){
    touch=true;
    depth=max(depth,-d->contact[j].dist);
    if(!hit)printf("CONTACT %.4f %s\n",t,mj_id2name(m,mjOBJ_BODY,m->geom_bodyid[g[0]+g[1]-ball]));
   }
  }
  log<<t<<','<<ground<<','<<d->qvel[6]<<','<<d->qvel[7]<<'\n';
  hit=touch;
 }
 printf("Peak boot overlap %.2f mm\n",depth*1000);
 mj_deleteData(d);mj_deleteModel(m);
}
