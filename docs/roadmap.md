# House Two roadmap

The first complete version stood on 2026-12-31: all rooms, the yard, and the light. The owner has not walked through it yet. Nothing is online or pushed.

## Open

- [ ] The owner looks at the house and says what is wrong.
- [ ] Better sources for the pictures that are stand-ins, see `wall-art.md`.
- [ ] Speed: the front view is far over the budget, see `speed.md`. Try a mid-range computer and a phone.
- [ ] Put it online at the owner's address for it, once they say so. Then the questions in section 15 of `AGENTS.md`.
- [ ] Water in the waterfall at the pool.

## Later, when the owner asks

- Chores, games, and other add-ons. The code of the sister project is still here, switched off in `web/src/house.ts`.

## How the sister project was built

The phases, in order. All of them are done.

0. **Setup.** Tools, repo structure, calibration room, including one working mirror and
   one lit door that opens. Add one tree, one shrub, and one flower
   patch in the breeze, to prove the look and cost early.
   The room also has one window, two switched lights, and all four times of day. Compare
   layers with live bounce light there, against a Cycles render, and measure both.
1. **Measure.** `house.json` and room specs from the floor plan, listing, and videos.
   List every light and switch in `lights.json`.
   Check that rooms plus wall thicknesses add up across the whole house.
2. **Blockout.** The whole house and yard as plain gray shapes, walkable in the
   browser, with furniture as labeled boxes, doors that open, and seats to sit on. Cheapest time to fix
   dimensions and door swings.
3. **Pilot room.** Finish `living` completely, including sitting on the sofas and the TV with its light. It tests fabric, polished black, wood,
   large windows, and a vaulted ceiling. It sets the quality bar, the asset
   process, and the real budgets.
4. **Interior.** Remaining rooms, in parallel, each with its working seats, TV, faucets, and toilet. The
   adjustable bed is part of `primary-bedroom`, and the drinks part of `kitchen`.
5. **Exterior.** House, deck, shed, swing set, landscaping, woods, street.
6. **Polish and launch.** Performance, phones, final staging pass, privacy check.
7. **Ride-on mower.** A lawn mower parked in the shed that visitors can climb on, drive out, and
   use to mow the lawn, with a drink in one hand if they are holding one. Cut grass stays short behind it, with stripes.
   Build the lawn in phase 5 so its height can change from place to place.
8. **Characters.** People visible in the mirrors. Visitors pick one of four, loosely based on the
   owner's family, male and female. The owner gives photos when this phase starts. They walk, stand,
   sit, and turn with the visitor, and show what the visitor is holding.
9. **Visitors together.** People on the site at the same time see each other in the house. See "Visitors
   together" in section 10.
