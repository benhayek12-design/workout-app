# Compare pictures by script

**The problem.** A small change in one body script can change many pictures, and nobody notices.

**What professionals do.** Blender's own developers keep a stored picture for each test. After a change they make the picture again, and a script compares both, dot by dot, with a small limit for noise.

**Where we use it.** After any change to a film script, `python -B _tools/compare.py` makes the stored previews again, in another folder, and compares them. All 24 take about 20 minutes, most of it for the soft shoulders of the Overhead extension. One character of another exercise takes half a minute. Explain each difference, or bring the old look back.

**What is noise.** The graphics card never makes exactly the same picture twice. On December 31, 2026 the same script was filmed twice. Of 14.6 million values, at most 50 were different by more than 4 of 255, and the largest step was 17. So a picture counts as changed when more than 100 values differ by over 4, more than 30 by over 16, which is ten single dots, or one by over 32. A large preview is a webp. It is pressed together, and that spreads the noise, so there half a percent of the values may differ by over 4. A small fault could hide in so many. So the script also looks at each small square of 32 dots: a fifth of its values may differ, and the same pictures, filmed twice, had a tenth at most. `test_clip.py` damages pictures on purpose, and the script has to find it.

**The numbers count too.** An exercise from the film room has a page with numbers. A number that changed is a change. So is a new number that is over its limit.

**What it found first.** The film script was split into smaller ones, and all 24 pictures stayed the same. An elbow correction that was a tenth weaker was noticed at once.

**Source.** [Blender's render tests](https://projects.blender.org/archive/blender-archive/src/branch/main/tests/python/modules/render_report.py)
