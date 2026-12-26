import assert from 'node:assert/strict'
import {Ball,r} from './physics.mjs'
function shoot(...args){
 const ball=new Ball(...args)
 for(let i=0;i<9500&&!ball.crossed;i++){
  ball.step()
  assert(ball.p.y>=r && Number.isFinite(ball.p.length()))
 }
 return ball
}
const a=shoot(88,14,-7,8),b=shoot(88,14,-7,0)
assert(a.scored&&b.scored&&a.p.x>b.p.x)
assert.deepEqual(a,shoot(88,14,-7,8))
assert(!shoot(67,33,0,0).scored)
assert(shoot(44,0,2,0).scored)
assert(shoot(100,10,10.54,0).hits>0)
assert(shoot(145,5,10.54,0).hits>0)
assert(shoot(5,0,0,0).v.length()<.001)
console.log('OK',a.p.x-b.p.x)
