set -eu
M=$(MUJOCO_GL=disable python -c 'import mujoco, pathlib;print(pathlib.Path(mujoco.__file__).parent)')
g++ -O2 -std=c++20 -I"$M/include" sim.cpp "$M/libmujoco.so.3.3.7" -Wl,-rpath,"$M" -o reactive
for mode in 0 2 1; do
 ./reactive "$mode" >"trial$mode.log"
 cp motion.csv "trial$mode.csv"
 cp decisions.csv "target$mode.csv"
done
