# Power architecture options

Reviewed 2026-11-03. This compares manufacturer-documented examples and the
robot's saved actuator reservations. It does not select a pack, approve a
converter, or provide wiring/procurement instructions.

## What the design currently asks for

The installed CAD ledger contains 20 represented actuator units with 12.818 kg
of combined catalog mass. The hips, knees and ankle crank drives use twelve
AK80-64 units. The shoulder yaw/pitch axes and elbows use six AK45-36 units.
The wrists use two AK45-10 units. The [current inventory](../../../design/appearance-v1/body-candidate-actuator-inventory.json)
ties each unit to its CAD IDs and counts split rotor/case geometry once.
The earlier 26-actuator electrical concept includes additional motor families
and serves as a historical comparison. The remaining axes and exact drive
variants still need a final selection.

The two AK45 families are nominally 24 V. CubeMars lists the AK80-64 at 24/48 V
with rated output speeds of 23/48 rpm respectively. This makes a single 24 V
domain worth testing with the currently represented mechanisms. Check the exact
controller revision and the available speed at required joint loads before
selecting it, particularly through the ankle transmission. [AK80-64](https://www.cubemars.com/goods.php?id=1143) · [AK45-36](https://www.cubemars.com/product/AK45-36.html) · [AK45-10](https://www.cubemars.com/product/ak45-10-v3-0-kv75-robotic-actuator.html).

```powershell
.venv/Scripts/python.exe tools/engineering/audit_candidate_actuators.py
```

The P45B reservation is arithmetic for 12S2P: 43.2 V nominal, 50.4 V full charge,
388.8 Wh nominal energy and 1.68 kg of bare cells. It is not a battery pack.
Cells, a BMS, fuses, wiring, insulation, enclosure, retention, charger and charge
acceptance during motor regeneration remain unqualified.

The CubeMars [AK60-4820-1C-A2 driver manual](https://www.cubemars.com/images/file/202511/AK60-4820-1C-A2%20Driver%20Installation%20Instructions.pdf)
publishes 48 V rated and 18–52 V allowable input for that board family, while
the [AK80-64 product page](https://www.cubemars.com/goods.php?id=1143) offers
24/48 V ratings. The exact driver
hardware in the planned AK80 revisions is not yet tied to that 52 V specification.
Even if applicable, 12S reaches 50.4 V and leaves just 1.6 V to the stated board
limit. Do not assume this covers bus transients or regenerative braking. A
different manufacturer 13S Li-ion robot pack example reaches 54.6 V, above that
published allowance.

## Manufacturer-packaged examples

Unitree describes its G1 as using a 13-series lithium battery with a quick-release
9 Ah smart battery and a 54 V, 5 A charger. It reports about two hours of runtime
for the complete G1. It does not publish the standalone pack's mass, dimensions,
energy, discharge rating or BMS regenerative limits on the specification page.
That runtime belongs to the G1 system, not this robot. It is a good example of
integrating a removable pack with the robot's charger and maintenance system.

LiTech's LP13S7P15A120AL001 mobile-robot pack is specified at 46.8 V nominal,
29.4 Ah, 1,375.92 Wh and 7.5 kg. It includes an IP67 BMS with CAN and separate
charge/discharge ports; its page states 120 A continuous and 150 A for 10-second
peak discharge. Its listed dimensions are 350 × 177 × 100 mm. It is much larger
than the present torso reservation. The product page does not specify its matched
charger or charge current, and its 54.6 V top voltage exceeds the 52 V allowance
on the cited CubeMars driver-board family. It is an example of an industrial
robot pack, not an electrically compatible part selected for this design.

For a separate 24 V domain, Murata's FORTELION all-in-one module specifies
25.6 V, 21 Ah, 537 Wh, 60 A continuous discharge, 100 A for five seconds, 42 A
maximum charge, CAN/U-art BMU, IP54, about 6.5 kg and 195 × 132 × 180 mm. The
product page does not specify a matched charger. Its size and mass illustrate the
real cost of adding a second independent battery domain to a small humanoid.

The manufacturer pages provide no comparable current pack and charger quote for
this robot. Prices and custom-pack terms remain open, especially against the
rough $25,000 whole-robot target.

## Architecture choices

**Choose one actuator voltage.** This uses one battery, one charging route and
a common regenerative bus. Verify the exact controller version for every axis,
then check the combined torque, speed, current, control and packaging demands
at that bus voltage.

**Use one high-voltage pack and convert to 24 V.** This can preserve the mixed
motor concept with a single removable pack, but a buck converter may not accept
energy returned by motors during braking. A bidirectional converter must safely
manage energy in both directions; alternatively engineer a 24 V bus clamp/dump
load for worst-case regeneration. The high-voltage battery/BMS also needs a safe
energy path when it is full, cold or disconnected.

**Use separate 24 V and 48 V packs.** Dedicated buses and chargers can simplify
voltage conversion, but two packs add mass, service and charging work, interlocks,
state-of-charge coordination and another fault boundary. Both buses still need
safe regeneration handling. Model the second cassette and its service procedure
before considering this option.

**Continue the custom 12S2P cell concept.** The 50.4 V full-charge value is close
to one published 52 V driver-board limit and leaves little allowance for
transients. Pack protection and charging are wholly undefined, and a 24 V rail
is still needed. Keep it as a design study until its BMS, fuse, thermal, charger,
retention and regenerative-current behaviour are specified and verified.

## Evidence needed before choosing

Identify every motor and controller in the final 24-DOF mechanism, with the exact
permitted operating range, current limits, voltage transients and fault behavior.
Calculate the synchronized power demand during stance and movement, and measure
return energy during stopping and falling. Then size the pack, BMS, connectors,
fuses, wiring, converter or bus clamp, and matched charger together.

The robot should keep hearing available while powered, so include microphones,
compute, sensing and audio standby in the energy budget. Measure idle/listen,
standing, walking and demanding motion separately. Runtime remains unknown until
those loads and an approved battery are modeled or measured.

Do not wire the 12S reservation, run separate-voltage packs, choose a charger,
or publish a runtime estimate from the evidence presently available. The
machine-readable comparison at `design/appearance-v1/power-architecture-options.json`
contains full manufacturer source links, data limits and the open selection gates.
