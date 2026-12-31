# Compare pictures by script

**The problem.** A small change in one body script can change many pictures, and nobody notices.

**What professionals do.** Blender's own developers keep a stored picture for each test. After a change they make the picture again, and a script compares both, dot by dot, with a small limit for noise.

**Where we use it.** After any change to a film script, `python -B _tools/compare.py` makes the stored previews again, in another folder, and compares them. All 24 take about 8 minutes. One character of one exercise takes half a minute. Explain each difference, or bring the old look back.

**What is noise.** The graphics card never makes exactly the same picture twice. On December 31, 2026 the same script was filmed twice. Of 14.6 million values, at most 50 were different by more than 4 of 255, and the largest step was 17. So a picture counts as changed when more than 100 values differ by over 4, more than 10 by over 16, or one by over 32.

**What it found first.** The film script was split into smaller ones, and all 24 pictures stayed the same. An elbow correction that was a tenth weaker was noticed at once.

**Source.** [Blender's render tests](https://projects.blender.org/archive/blender-archive/src/branch/main/tests/python/modules/render_report.py)
