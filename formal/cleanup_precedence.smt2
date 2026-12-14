; Abstract effective outcome arbitration for one body and two completed cleanups.
; 0 success, 1 throw, 2 raise, 3 panic, 4 cancel, 5 host fatal/forced termination.
; Each position is a distinct occurrence; earliest wins ties.
; Does not prove callback conversion, cleanup execution or CONTROL delivery.
(set-logic QF_LIA)
(declare-const a Int)
(declare-const b Int)
(declare-const c Int)
(assert (and (<= 0 a) (<= a 5) (<= 0 b) (<= b 5) (<= 0 c) (<= c 5)))
(define-fun ab () Int (ite (> b a) b a))
(define-fun abid () Int (ite (> b a) 1 0))
(define-fun rank () Int (ite (> c ab) c ab))
(define-fun id () Int (ite (> c ab) 2 abid))
(define-fun selected ((i Int)) Int (ite (= i 0) a (ite (= i 1) b c)))
(define-fun count ((x Bool)) Int (ite x 1 0))
(define-fun errors () Int (+ (count (> a 0)) (count (> b 0)) (count (> c 0))))
(define-fun retained () Int (+ (count (and (> a 0) (distinct id 0))) (count (and (> b 0) (distinct id 1))) (count (and (> c 0) (distinct id 2)))))
(define-fun control () Int (+ (count (= a 3)) (count (= b 3)) (count (= c 3))))
; Maximal precedence and exact selected occurrence.
(push)(assert (or (< rank a) (< rank b) (< rank c) (distinct rank (selected id))))(check-sat)(pop)
; Earliest tied occurrence.
(push)(assert (or (and (= rank a) (distinct id 0)) (and (< a rank) (= b rank) (distinct id 1))))(check-sat)(pop)
; Lossless count of secondary failure obligations.
(push)(assert (distinct errors (+ retained (count (> rank 0)))))(check-sat)(pop)
; Ordinary trap cannot intercept any stronger outcome.
(push)(assert (and (= rank 1) (or (> a 1) (> b 1) (> c 1))))(check-sat)(pop)
; Cancellation plus any panic retains a CONTROL obligation.
(push)(assert (= rank 4))(assert (or (= a 3) (= b 3) (= c 3)))(assert (= control 0))(check-sat)(pop)
; Controls: last-wins demotes stronger failure; >= tie replacement changes identity;
; only-primary reporting loses a cleanup panic; success is reachable.
(push)(assert (> rank c))(check-sat)(pop)
(push)(assert (= a b))(assert (> a 0))(assert (< c a))(assert (distinct id 1))(check-sat)(pop)
(push)(assert (= rank 4))(assert (> control 0))(assert (> retained 0))(check-sat)(pop)
(push)(assert (= rank 0))(check-sat)(pop)
