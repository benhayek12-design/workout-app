# iPhone review for each app stage

One job: give Ben a draft on his phone that he can open without a problem.

Ben approved [Workout · iPhone Review](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/) for anyone with the link, without sign-in. Use this separate Site for drafts. Never send a `*.preview.chatgpt.site` portal, localhost or a workspace address as the phone link. Those portals have repeatedly denied Ben access.

1. Follow [the review build and access check](../app/README.md#publish-an-iphone-review-build). Update the existing Site from the tested working branch. Git pushes to workout-app do not refresh it.
2. Run `python3 _tools/check_review.py` from the repo root against that build. A local test or an HTTP 200 alone can miss a sign-in page or an older version.
3. Give Ben the verified review URL, the tested commit and direct links to the comparison images. If verification fails, fix it or report the blocker and give the images. Keep the iPhone check open until Ben confirms it.

The GitHub Pages link shows the approved release. Even when review access fails, keep `main` unchanged until Ben explicitly approves publishing.

What Ben tests there is on [its own page](test-on-iphone.md).
