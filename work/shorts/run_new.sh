cd /tmp/claude-0/s/304374518104/scratchpad/shorts
for id in s21 s22 s23 s24 s25 s26; do python3 scompose.py $id > out_$id.log 2>&1; echo "$id done" >> compose_new.txt; done
echo ALLDONE >> compose_new.txt
