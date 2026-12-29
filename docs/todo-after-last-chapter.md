# To do after the last chapter (temporary)

Fixes that wait for the "After the last chapter" step in `docs/chapter-workflow.md`. Hand fixes
made earlier would be undone: every `build.py chapter` run relinks the whole manual. Add new
cases while building a chapter; delete this file when the list is done.

## Links to a page shared by two topics

A page link goes to the topic at the top of the target page, but the cross-reference may mean
the topic that starts further down that page. Point each link below to the topic it means, or
teach `relink` the case (for example: when a topic starts on the target page and the reference
names it, link to that topic).

Toyota Corolla PZ49X-12T06-EN:

| Link | Printed on | Opens now | Means |
|---|---|---|---|
| →P.109 | pp. 100, 296 | Gauges and meters (12.3-inch display) | Multi-information display (7-inch display) |
| →P.115 | pp. 104–107, 296 | Multi-information display (7-inch display) | Multi-information display (12.3-inch display) |
| →P.122 | p. 122 | Multi-information display (12.3-inch display) | Head-up display |
| →P.126 ("Energy monitor") | pp. 113, 114, 118 | Head-up display | Energy monitor/consumption screen |
| →P.152 | pp. 132, 158, 176 | Back door | Smart entry & start system |
| →P.166 | p. 32 (chapter 1, "→P.165, 166") | Inside rear view mirror | Outside rear view mirrors |
| →P.198 | p. 99 | Power (ignition) switch | EV drive mode |
| →P.200 | pp. 100, 104–106, 123, 179, 181, 192, 209 | EV drive mode | Hybrid transmission (vehicles without paddle shift switches) |
| →P.207 ("Turn signal indicator") | p. 98 | Parking brake | Turn signal lever |
| →P.210 | p. 99 | Parking brake | Brake Hold |
| →P.217 | pp. 98, 235, 522 | Headlight switch | AHB (Automatic High Beam) |
| →P.220 | pp. 235, 522 | AHB (Automatic High Beam) | AHS (Adaptive High-beam System) |
| →P.266 | pp. 123, 235, 524 | PDA (Proactive driving assist) | RSA (Road Sign Assist) |
| →P.287 | pp. 98, 235, 524 | Emergency Driving Stop System | Speed limiter |
| →P.290 | pp. 191, 525 | Speed limiter | BSM (Blind Spot Monitor) |
| →P.295 | pp. 191, 315, 526 | BSM (Blind Spot Monitor) | Toyota parking assist-sensor |
| →P.302 | pp. 98, 191, 525 | Toyota parking assist-sensor | RCTA (Rear Crossing Traffic Alert) function |
| →P.323 | pp. 99, 202, 203, 205, 326, 331, 341, 526 | Safe Exit Assist | Driving mode select switch |
| →P.419 ("Air conditioning filter") | p. 342 | Wheels | Air conditioning filter |
| →P.379 (hybrid battery air intake vent) | p. 380 | Cleaning and protecting the vehicle exterior | Cleaning and protecting the vehicle interior (the printed page; the vent cleaning itself is on P.421) |
| →P.429 ("Light bulbs") | pp. 385, 428 | Checking and replacing fuses | Light bulbs |
| →P.453 ("Follow the instructions displayed on the multi-information display", "Warning message") | pp. 100, 110, 116, 155, 446, 449, 450 | If a warning light turns on or a warning buzzer sounds | If a warning message is displayed |
| →P.436 ("The emergency flashers will turn on automatically") | p. 39 | If your vehicle has to be stopped in an emergency | Emergency flashers |
| →P.488 ("When an electronic key is lost", "If you lose your mechanical keys") | pp. 133, 134 | If the electronic key does not operate properly | If you lose your keys |
| →P.490 ("The 12-volt battery may be discharged") | p. 487 | If the electronic key does not operate properly | If the 12-volt battery is discharged |
| →P.400 (tires, tire pressure warning system reset, warning valve and transmitter) | pp. 471, 481, 486 | 12-volt battery | Tires |
| →P.386 ("Open the hood") | p. 491 | Do-it-yourself service precautions | Hood |
| →P.295 (sensors of the Toyota parking assist-sensor and PKSB) | p. 455 | BSM (Blind Spot Monitor) | Toyota parking assist-sensor |

Pages 436 and 488 open two topics each, both starting on the page. `page_links` then links the
page to the later topic, although the earlier one opens the page; the rule ("topic at the top of
the page") would pick the earlier one. Links meaning the later topic (p. 488: "If the electronic
key does not operate properly", pp. 133, 134, 155, 157, 487, 518) are right today and would break if
only that rule were fixed.
