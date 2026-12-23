#!/bin/sh
# Every figure results.md quotes, from delivery/, sim/ and docs/ alone. Run from the design directory:
#   sh sim/run_all.sh [OUTDIR]      (default sim/out, must be empty or absent; python3 with numpy, ngspice; 1.5 h on 8 cores)
# It regenerates delivery/ (sim/gen.py, netlist.py, cost.py), so compare delivery/ with your copy afterwards.
# Exit status 0 only if every step and job exits 0 and summary.py finds the expected number of results, none missing
# and none outside the limits it judges.
cd "$(dirname "$0")/.." || exit 1
O=${1:-sim/out}; mkdir -p "$O" || exit 1
[ -z "$(ls -A "$O")" ] || { echo "run_all: $O is not empty" >&2; exit 2; }
export O OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
BAD=0
step() { name=$1; shift; "$@" > "$O/$name.out" 2>&1; rc=$?; echo "$name rc=$rc"; [ $rc = 0 ] || BAD=1; }
step build sh -c 'python3 sim/gen.py && python3 sim/netlist.py && python3 sim/cost.py'
[ $BAD = 0 ] || { echo "run_all: FAIL (build)"; exit 1; }
step test_calib sh -c 'cd delivery && python3 -B test_calib.py'
step rx9 python3 sim/rx9.py
step test_summary sh -c "cd sim && python3 test_summary.py"
step interlock python3 sim/interlock.py
step i2c python3 sim/i2c.py
step corners python3 -W ignore sim/s17/corners.py 8
step prep python3 -W ignore sim/s15/prot.py 1 -prep
step prepf python3 -W ignore sim/force.py 1 -prep
jobs() {
 for j in 13.56:high:nom:1.0:4.5 6.765:high:hi:0.75:5.25 29.7:high:hi:0.75:4.5 29.7:low:lo:0.75:4.5; do echo "rx5full $j"; done
 echo "rx5d2 3.234"; echo "rx5d2 3.2"; echo "rx5d2 3.17"; echo "rx5d2 3.0"; echo "tx8 -"; echo "tx8s -"; echo "calgain -"; echo "extremes -"
 for m in reset idle rxlo rxhi tx cal; do echo "supply $m"; done
 echo "ilctl 22pF"; echo "ilctl mutant"; echo "adcz main"; echo "adcz replica"; echo "adcz mutant"; echo "fullfact -"
 for t in i v; do echo "routine ${t}_off"; for m in reset rxlo rxhi tx; do for f in v5first duefirst; do echo "routine ${t}_${m}_$f"; done; done; done
 for t in i v; do for k in A B; do for m in tx rxhi; do for f in v5first duefirst; do echo "force ${t}_${k}_${m}_$f"; done; done; done; done
 for d in i v; do for k in A B; do for m in rxhi tx reset rxlo; do
   echo "prot ${d}_${k}_${m}_v5first"; echo "prot ${d}_${k}_${m}_duefirst"; done; done; done
}
N=$(jobs | wc -l)
jobs | xargs -P ${RUN_JOBS:-8} -L 1 sh -c '
 k=$0; a=$1; f=$(echo "$a" | tr ":." "__")
 case $k in
  rx5full)  timeout 5000 python3 -W ignore sim/s14/rx5full.py 1 $a > "$O/j_rx5_$f.out" 2>&1 ;;
  rx5d2)    RX5_D2=$a timeout 5000 python3 -W ignore sim/s14/rx5full.py 1 13.56:high:nom:1.0:4.5 > "$O/j_rx5d2_$f.out" 2>&1 ;;
  tx8)      timeout 5000 python3 -W ignore sim/s14/tx8cal.py > "$O/tx8cal.out" 2>&1 ;;
  tx8s)     timeout 5000 python3 -W ignore sim/s14/tx8cal.py startup > "$O/tx8startup.out" 2>&1 ;;
  calgain)  timeout 3000 python3 -W ignore sim/s15/calgain.py > "$O/calgain.out" 2>&1 ;;
  extremes) timeout 5000 python3 -W ignore sim/s14/extremes.py 1 "$O/extremes.out" > "$O/extremes.log" 2>&1 ;;
  supply)   timeout 3000 python3 -W ignore sim/s15/supply.py $a > "$O/sup_$a.out" 2>&1 ;;
  routine)  timeout 5000 python3 -W ignore sim/s14/routine.py 1 "$O/j_routine_$a.out" $a > "$O/j_routine_$a.log" 2>&1 ;;
  adcz)     # main and the replica control must pass (exit 0); the mutant control (clamp base grounded) must FAIL (exit 1)
            if [ "$a" = main ]; then timeout 3000 python3 -W ignore sim/adcz.py > "$O/adcz.out" 2>&1
            elif [ "$a" = replica ]; then timeout 3000 python3 -W ignore sim/adcz.py REPLICA > "$O/adcz_replica.out" 2>&1
            else timeout 3000 python3 -W ignore sim/adcz.py MUTANT > "$O/adcz_mutant.out" 2>&1; [ $? = 1 ]; fi ;;
  fullfact) timeout 20000 python3 -W ignore sim/s27/fullfact.py 12 "$O/fullfact.out" > "$O/fullfact.log" 2>&1 ;;
  ilctl)    # controls of the interlock test: each must make it FAIL (exit 1); the step passes only if it does
            if [ "$a" = 22pF ]; then IL_CS=22p IL_JOBS=8 timeout 3000 python3 -W ignore sim/interlock.py > "$O/interlock_22pF.out" 2>&1; else IL_MUT=1 IL_JOBS=4 timeout 3000 python3 -W ignore sim/interlock.py > "$O/interlock_mutant.out" 2>&1; fi
            [ $? = 1 ] ;;
  force)    timeout 3000 python3 -W ignore sim/force.py 1 "$O/j_force_$a.out" $a > "$O/j_force_$a.log" 2>&1 ;;
  prot)     timeout 3000 python3 -W ignore sim/s15/prot.py 1 "$O/j_prot_$a.out" $a > "$O/j_prot_$a.log" 2>&1
            # ngspice sometimes stops on one step size (i_B_rxlo_duefirst at 5 ns and 4 ns): rerun that case at 6 ns, once, and say so
            if grep -q "NOT RUN" "$O/j_prot_$a.out" 2>/dev/null || [ ! -s "$O/j_prot_$a.out" ]; then
              echo "$a: 5 ns step stopped; rerun at 6 ns" > "$O/j_prot_$a.retry"; rm -f "$O/j_prot_$a.out"; mv "$O/j_prot_$a.log" "$O/j_prot_$a.log5ns"
              PROT_STEP=6e-9 timeout 3000 python3 -W ignore sim/s15/prot.py 1 "$O/j_prot_$a.out" $a > "$O/j_prot_$a.log" 2>&1
            fi ;;
  *) false ;;
 esac
 rc=$?; echo $rc > "$O/rc_${k}_$f"
 echo "$(date +%T) done $k $a rc=$rc"
' || BAD=1
done_=$(ls "$O"/rc_* 2>/dev/null | wc -l); failed=$(grep -L '^0$' "$O"/rc_* 2>/dev/null | wc -l)
echo "jobs: $N listed, $done_ finished, $failed failed"
[ "$N" = "$done_" ] && [ "$failed" = 0 ] || BAD=1
cat "$O"/j_rx5_*.out > "$O/rx5full.out"; cat "$O"/j_rx5d2_*.out > "$O/rx5d2.out"; cat "$O"/j_routine_*.out > "$O/routine_all.out"; cat "$O"/j_prot_*.out > "$O/prot_all.out"; cat "$O"/j_force_*.out > "$O/force_all.out"
python3 sim/summary.py "$O" > "$O/summary.out" 2>&1; rc=$?; echo "summary rc=$rc"; [ $rc = 0 ] || BAD=1; cat "$O/summary.out"
[ $BAD = 0 ] && echo "run_all: PASS" || echo "run_all: FAIL"
exit $BAD
