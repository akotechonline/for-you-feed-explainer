# Social posts you can copy (X or LinkedIn)

Take screenshots from the Streamlit app first, then paste each block as its own post.

---

### Post 1 — Hook

X open-sourced the code behind the For You feed.

I spent a weekend turning it into something you can actually *play with* — fake users, fake posts, no real data.

Here's what I learned 🧵

GitHub: https://github.com/akotechonline/for-you-feed-explainer

---

### Post 2 — It's a pipeline, not one magic model

Your feed isn't sorted by a single "relevance" number. It's a chain:

• **Thunder** — posts from people you follow  
• **Phoenix** — finds interesting posts from outside your network  
• **A ranker** — guesses what you might do (like, repost, dwell, block…)  
• **Home Mixer** — mixes those guesses into one score, spreads out repeat authors, filters junk  

[Screenshot: Ranked feed tab — green Thunder vs blue Phoenix labels]

---

### Post 3 — Fifteen guesses, one score

For each post the system asks: how likely is a like? A repost? Time spent reading? A block?

Each answer gets a weight. Add them up → that's the score.

Posts you'd probably block or mute pull the score *down*, not just up.

[Screenshot: "Why this post?" bar chart]

---

### Post 4 — Product knobs matter as much as the model

I added sliders for dwell, repost, and favorite weights.

Crank up dwell → longer reads and video climb the feed.

Same predictions, different priorities. That's how feeds get tuned in practice.

[Screenshot: sidebar slider + feed order before/after]

---

### Post 5 — Same author three times? Not all at the top.

After scoring, repeat authors get a small penalty: 1st post full score, 2nd a bit less, 3rd less again.

So one viral account can't dominate your whole screen.

[Screenshot: author diversity table for @ml_researcher]

---

### Post 6 — Half the job is what you never see

Before ranking, the system drops duplicates, old posts, stuff you've already seen, blocked people, bad keywords, spam…

In my demo, 4 fake posts never even get scored.

[Screenshot: Filter funnel tab]

---

### Post 7 — Link + close

Built from xai-org/x-algorithm (open source)  
+ my own Streamlit explainer and Python scoring demo  
+ 100% synthetic data  

Repo: https://github.com/akotechonline/for-you-feed-explainer

Built by @akotechonline — questions welcome (DM or akotechonline@gmail.com).

If you're hiring in recsys or ML: happy to walk through it.

---

## 60-second video script

1. **0:00** — Open app, **Ranked feed** tab. Point at Thunder vs Phoenix.  
2. **0:15** — **Why this post?** — scroll the bar chart for one post.  
3. **0:30** — Move **dwell** slider to 2×, show a post moving up.  
4. **0:45** — **Filter funnel** — "four posts never made it here."  
5. **0:55** — Show GitHub README URL.

---

## Screenshots to capture

- [ ] Ranked feed (7 posts, source badges)  
- [ ] Why this post? (pick the sports video or the "rage bait" post)  
- [ ] Slider before/after on dwell  
- [ ] Filter funnel chart  
- [ ] Author diversity (@ml_researcher has 3 posts)
