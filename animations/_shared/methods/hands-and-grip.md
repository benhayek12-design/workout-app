# Hands and grip

What we learned while posing the first six exercises. The fields are in [the movement format](../motion-format.md#hands-and-grip).

- **One dumbbell in two hands.** Use `"hand": "Both"`. The open hands sit under the top plate. The angles are in `PLATE` in the film script. The goblet squat needs the fingers around the rim, and that does not exist yet.
- **Straight wrists on a barbell.** The tool lines the wrists up with the bar, but they can still bend toward the palm. `"LeftHand"` in both poses fixes that: -15 for Hercules, -12 for David, and `[7, 0, 10]` for Luna and Athena.
- **Both hands hold one rigid bar.** Check both on the same bar. With two dumbbells check each hand for itself.
- **The chest of Athena and Luna.** When the arm goes across the body, a smaller turn keeps the dumbbell off the chest. `"clear": false` stops the tool from moving the arms out by itself.
- **Values under `only` are merged.** A character keeps the main `LeftHand` unless you set it to `[0, 0, 0]`.
- **`LOOK` lines can be wrong** when the gap is under 1 cm. Look at a `--large` picture before you change a pose.
