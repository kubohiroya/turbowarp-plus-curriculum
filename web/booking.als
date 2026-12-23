sig Guest, Seat {}
one sig Desk { taken: Guest -> Seat }
pred valid[r: Guest -> Seat] {
  all g: Guest | lone g.r
  all s: Seat | lone r.s
}
assert SeatOnly {
  let r = Desk.taken | all g: Guest, s: Seat |
    (valid[r] and no r.s) implies valid[r + (g -> s)]
}
assert Both {
  let r = Desk.taken | all g: Guest, s: Seat |
    (valid[r] and no r.s and no g.r) implies valid[r + (g -> s)]
}
check SeatOnly for exactly 2 Guest, exactly 2 Seat expect 1
check Both for exactly 2 Guest, exactly 2 Seat expect 0
