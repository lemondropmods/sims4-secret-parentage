# Lemondrop Mods: Secret Parentage

## 1. Project overview

Secret Parentage is a Sims 4 **script mod** by Lemondrop Mods.

A child born from an affair grows up believing their parent's spouse is their parent. The truth comes out when they become a teen.

It was built for a Cottagecore legacy challenge, but works in any save. It does **not** require the Royalty & Legacy expansion pack.

Repository: https://github.com/lemondropmods/sims4-secret-parentage
Main website: https://lemondropmods.github.io/

## 2. Current features

Describe only features that exist in `src/secret_parentage.py`. Do not invent features.

- **Birth detection.** When a baby is born into the active household, the mod checks whether either parent is married to someone who is not the baby's other parent. Gender-neutral.
- **Birth choice pop-up.** Three options:
  - Keep it secret
  - Keep it secret, the spouse knows
  - Tell the truth

  Twins and triplets share one pop-up.
- **Parent swap.** The spouse replaces the real parent in the family tree. The real parent is saved as a secret.
- **Teen reveal.** When the child ages up to teen, the real parent is restored and a notification appears.
- **Teen reactions.**
  - Anger moodlet, refreshed for about 3 game days.
  - Large friendship drop with the parent who had the affair.
  - Small friendship drop with the real parent.
  - If the spouse knew: friendship drop with the spouse.
  - If the spouse did not know: 60% chance the teen and spouse bond, 40% chance they drift apart.
- **Spouse drama.**
  - Spouse knew: sad moodlet and relationship hits at birth.
  - Spouse did not know: they learn the truth at the reveal, with anger, romance and friendship hits, and a notification.
- **Save safety.**
  - One data file per save slot.
  - Orphan entries are removed on load.
  - A reveal that was not saved restores the secret on reload.
  - Anger survives save and reload.
- **Label fix.** Corrects an EA family-tree bug where stepchildren appear as "son-in-law" / "daughter-in-law."

## 3. Technical constraints

### Language and build

- Sims 4 runs **Python 3.7**. All code must be Python 3.7 compatible.
- Always build inside the `sims4` conda environment:
  ```
  conda activate sims4
  python --version   # must be 3.7.x
  python build.py
  ```
- Building in the wrong environment produces `.pyc` files the game silently ignores.
- `build.py` compiles `src/` and writes `SecretParentage.ts4script` into the Mods folder.
- Check syntax before building:
  ```
  python -m py_compile src/secret_parentage.py && echo "No errors"
  ```

### Hard-won rules

- **Lazy-import UI modules.** Importing `ui.ui_dialog_notification` or `ui.ui_dialog` at module level freezes the loading screen. Import them inside functions.
- **Never import `sims4.*` inside a function** with `import sims4.x`. It makes `sims4` a local name and breaks `sims4.commands` earlier in the same function, silently. Use `from sims4.resources import Types` instead.
- **Wrap every patched game function in try/except** and always return the original result. A crash inside a hook must never break the game.
- **Command arguments.** Text arguments should have no type hint (`keyword=None`). Number arguments use `: int`.
- Script mods only reload after a **full game quit** (Cmd + Q). Returning to the main menu is not enough.
- Moodlets with names ending in **"Here"** are lot-based and do not survive a save load.

### Game hooks in use

| Game function | Purpose |
|---|---|
| `PregnancyTracker.initialize_sim_info` | Detect affair babies at birth |
| `AgingMixin.change_age` | Teen reveal |
| `Zone.on_loading_screen_animation_finished` | Cleanup and anger resume on load |
| `FamilyTreeService.get_family_relationship_bit` | Stepchild label fix |

Key genealogy functions: `get_parent_relation`, `set_parent_relation`, `identify_parent_relation`, `clear_parent_relations`, `get_parent_sim_ids`.

Key tree service functions: `clear_family_relations_between`, `set_genealogy_bits`, `get_spouses_of_sim`.

If a game update breaks the mod, check these names first.

### Reference game scripts

Decompiled game scripts live in `~/SimsModding/game-scripts/`. They are EA's copyrighted code.

- **Never copy EA code into this repository.**
- **Never commit `game-scripts/`.**
- Calling game functions from our own code is fine.

### Data files

Stored next to the mod in the Mods folder:

- `SecretParentage_<saveGUID>.json`: secrets for one save
- `SecretParentage_<saveGUID>_anger.json`: active anger timers
- `SecretParentage_data.json`: legacy shared file, migrated automatically
- `SecretParentage_search.txt`: debug search output

Never commit these files.

### Debug commands

All commands start with `secret.` and are for testing:

`hello`, `parents`, `list`, `listall`, `setfather`, `swapparent`, `hide`, `reveal`, `secrets`, `cleanup`, `react`, `anger`, `calm`, `buff`, `findbuff`, `findbit`, `relbits`, `fixlabel`

Keep them working. Do not remove them without asking.

## 4. Coding style

- Python 3.7.
- Small, focused functions.
- Constants in UPPER_CASE near the code that uses them (buff IDs, chances, durations).
- Player-facing text should be short, warm and story-like, in the style of the existing notifications.
- Use "their" for Sims. Never assume gender.
- No new dependencies.

## 5. Visual identity

The mod has no web page yet. Any README images, thumbnails, release graphics or a future website entry must match the main Lemondrop Mods website.

**Always prefer the actual design tokens from the main website's stylesheet.** Use the values below only as a fallback.

### Strawberry Lemonade palette

| Color | Hex | Usage |
|---|---|---|
| Cream | `#FFF9F1` | Primary background |
| Lemon yellow | `#FBE59A` | Thumbnail backgrounds, secondary accents |
| Strawberry pink | `#EAA4B7` | Decorative accents, dividers |
| Muted rose | `#B65E79` | Links, secondary headings |
| Dark espresso | `#49383E` | Primary text and headings |

Use a darker rose (around `#A33F62`) where contrast requires it.

No gradients. No cyan, green or navy.

### Typography

- **Fraunces:** titles and headings
- **DM Sans:** body text and metadata
- Fallbacks: Georgia and system sans-serif
- Lowercase branding: **lemondrop mods**

### Thumbnail

If a thumbnail is created for this mod, follow the Language Swap thumbnail style:

- Lemon-yellow background
- Cream central area
- Dark espresso title text
- Small muted-rose "lemondrop mods" branding
- Minimal decoration

Prefer **real in-game screenshots**, like a family tree with a hidden parent or the reveal notification.

No generic vector illustrations, floating shapes, oversized icons or AI-generated imagery.

### Website entry

If added to the main website, it belongs in the creation feed as a **gameplay mod**:

1. Thumbnail
2. Title: **Secret Parentage**
3. One- or two-sentence description
4. Download link (GitHub release)
5. Category: Gameplay mods

Follow the main website's own CLAUDE.md for layout.

## 6. README style

The README should read like a Sims player explaining their mod to another Sims player.

Include:

- What the mod does, in plain words
- How it plays out: birth, the choice, the teen reveal
- Installation:
  1. Download `SecretParentage.ts4script`
  2. Put it in `Documents/Electronic Arts/The Sims 4/Mods/` (at most one subfolder deep)
  3. Enable **Custom Content and Mods** and **Script Mods Allowed** in Game Options
  4. Restart the game
- Requirements: base game only
- The game version it was tested on. **Only state versions that were actually tested.**
- Known limitations, honestly stated
- The EA/Maxis disclaimer

Avoid:

- Marketing phrases ("seamlessly," "ultimate," "unlock")
- Excessive emojis
- Badges or shields
- Fake compatibility claims, release dates or version numbers
- Describing it as a free version of Royalty & Legacy

## 7. Known limitations

Keep this list honest and current:

- The anger moodlet is a placeholder (`Bitter Memory`), and its text mentions a place. A custom moodlet is planned.
- On reload, the anger moodlet is reapplied at a full 12 hours rather than its remaining time.
- Only babies born into the **active household** are checked.
- The real parent sees the secret child in their family tree as a friend. This is unintentional but currently harmless.

## 8. Planned for v2.0

Built with Sims 4 Studio, requiring a `.package` file alongside the script:

- A custom moodlet with the mod's own title and text
- A mailbox letter that only the teen can open, triggering the reveal

Do not start these without discussing the design first.

## 9. Workflow rules

- Work step by step. Explain each change briefly before making it.
- Test in a **test save**, never in the main legacy save.
- Commit after each working milestone with a clear message.
- **Do not commit, push, tag or publish a release without explicit permission.**
- Do not make unrelated changes.

## 10. Disclaimer

The Sims 4 is a trademark of Electronic Arts Inc. This mod is not created by, affiliated with, or endorsed by Electronic Arts or Maxis.
