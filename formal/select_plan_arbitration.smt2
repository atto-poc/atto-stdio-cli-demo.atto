; HOST_ONLY: mathematical transition obligations, not a runtime refinement.
(set-logic QF_LIA)
(declare-const turn Int)
(declare-const l Int)
(declare-const i Int)
(declare-const cap Int)
(declare-const used Int)
(declare-const live Bool)
(declare-const stop Bool)
(declare-const readyL Bool)
(declare-const readyI Bool)
(define-fun valid () Bool (and (<= 0 turn) (<= turn 1) (<= 0 l) (<= 0 i) (< 0 cap) (<= 0 used) (<= used cap)))
(define-fun commit () Bool (and live (not stop) (or readyL readyI)))
(define-fun winL () Bool (and commit readyL (or (not readyI) (= turn 0))))
(define-fun winI () Bool (and commit readyI (or (not readyL) (= turn 1))))
(define-fun nextL () Int (+ l (ite winL 1 0)))
(define-fun nextI () Int (+ i (ite winI 1 0)))
(define-fun nextTurn () Int (ite winL 1 (ite winI 0 turn)))
(define-fun nextUsed () Int (ite winL (ite (< used cap) (+ used 1) cap) used))
(define-fun nextLive () Bool (and live (not stop) (not commit)))
(assert valid)
; exclusive and total winner on commit
(push) (assert (not (= commit (xor winL winI)))) (check-sat) (pop)
; consumption only of the winning source, none for cancelled or missed selection
(push) (assert (not (= (+ (- nextL l) (- nextI i)) (ite commit 1 0)))) (check-sat) (pop)
(push) (assert (or (and (not winL) (not (= nextL l))) (and (not winI) (not (= nextI i))))) (check-sat) (pop)
; arbitrary positive ring capacity is preserved by one log commit
(push) (assert (not (and (<= 0 nextUsed) (<= nextUsed cap)))) (check-sat) (pop)
; cursor only changes on commit; continuously ready competitor wins next round
(push) (assert (and (not commit) (not (= nextTurn turn)))) (check-sat) (pop)
(push) (assert (and commit readyL readyI (= nextTurn turn))) (check-sat) (pop)
; no live registration after commit or cancellation
(push) (assert (and (or commit stop) nextLive)) (check-sat) (pop)
; feasibility checks: both-ready winners, miss, cancellation, full-cache append
(push) (assert (and live (not stop) readyL readyI (= turn 0) winL)) (check-sat) (pop)
(push) (assert (and live (not stop) readyL readyI (= turn 1) winI)) (check-sat) (pop)
(push) (assert (and live (not stop) (not readyL) (not readyI) nextLive (not commit))) (check-sat) (pop)
(push) (assert (and live stop readyL readyI (not nextLive) (not commit))) (check-sat) (pop)
(push) (assert (and winL (= used cap) (= nextUsed cap))) (check-sat) (pop)
; weakened policies have real counterexamples
(push) (assert (and commit readyL readyI (= turn 1) winI (not winL))) (check-sat) (pop)
(push) (assert (and live stop readyL (not commit) (and live (or readyL readyI)))) (check-sat) (pop)
(push) (assert (and winL (= used cap) (> (+ used 1) cap))) (check-sat) (pop)
