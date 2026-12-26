set -eu
DIR=${1:-.}
if [ "${2:-render}" = render ]; then
 for name in fast react compare; do
  case $name in
   fast) count=258 ;;
   react) count=291 ;;
   compare) count=270 ;;
  esac
  godot --audio-driver Dummy --fixed-fps 30 --write-movie "$DIR/$name.avi" --quit-after "$count" -- "$name"
 done
fi
ffmpeg -loglevel error -y -i "$DIR/fast.avi" -i "$DIR/react.avi" -i "$DIR/compare.avi" -filter_complex \
"[2:v]crop=640:720:320:0,split=2[un][ad];[un]trim=end_frame=135,setpts=PTS-STARTPTS[un0];[ad]trim=start_frame=135,setpts=PTS-STARTPTS[ad0];[un0][ad0]hstack,drawbox=x=639:y=0:w=2:h=720:color=white@0.8:t=fill[side];[0:v][1:v][side]concat=n=3:v=1:a=0[v]" -map "[v]" -an -pix_fmt yuv420p -crf 15 -c:v libx264 -movflags +faststart ../Sprint.mp4
