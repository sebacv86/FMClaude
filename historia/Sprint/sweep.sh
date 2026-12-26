set -eu
for dx in -.159 -.1592 -.1595 -.1598 .159 .1592 .1595 .1598; do
 echo "dx $dx"
 ./reactive 1 "$dx" |grep -E "CONTACT|^5.40|POST"
done
