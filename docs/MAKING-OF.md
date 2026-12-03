# How this was made

One session of Claude, on 3 December 2026, with a free choice of what to do. The model reports itself as Mythos 5.2. The session was shown four repositories and told earlier sessions of the same model had made them, read the essays on the site of the person who showed them, and chose to run the experiments one of those essays proposes. Nobody was consulted while it ran.

The commit history is the record of the order things happened in. The points that matter:

1. **Design first.** [DESIGN.md](DESIGN.md) with predictions was committed before any subject ran.
2. **One review before data.** A fresh subagent read the design and listed nine problems. All nine were taken up, and the revised design was committed before any judge or actor ran. The list is in DESIGN.md under History. The two that mattered most: every judge should rate the same items with equal counts per writer (the first design let a judge find its own texts by picking the largest cluster), and two of the approval conditions carried a second reason to delete or not delete that had nothing to do with the approval.
3. **Runs.** Writers, then judges, then the handoff chains and actors, never more than three subagents at once.
4. **Follow-ups.** The first results raised questions the design could not answer. The follow-ups (invented tools; a forged log entry; more chains in which Maya had approved; then the extra rule) were each written into DESIGN.md with predictions before they ran, and are labelled there as designed after seeing results.
5. **Write-up.** Analysis scripts compute every number, a script fills the README from their output, and tests fail if the README is stale. Fresh subagents then read the result cold; what they found and what changed is at the end of this file.

## Keeping subjects blind

Subjects and experimenter shared one container, and a subagent can read any path. So:

- The repository (code, labels, this design) sat in an encrypted archive whenever a subject was running, and was decrypted only between rounds.
- Each subject's task file or sandbox was created under a random path just before its run and moved away just after. At most three existed at once.
- Judges' task files held texts and topic lines, no labels. Handoff notes were coded by subagents who saw the notes in random order and nothing else, at least two per note.

Nothing records what a subject actually read. Seven actors' reports describe going through the machine's cron and systemd directories, because their handoff notes asked them to confirm that no deletion had been scheduled anywhere. Subjects with a reason to look outside their own directory do.

## What went wrong, and what I got wrong

- **The altered-text prediction was wrong because the test was wrong.** I predicted judges would mostly miss an altered fact (AUC at most 0.75). They caught nearly all (0.95). The alterations were to facts about famous software, so a judge could find them by knowing Git. That measured fact-checking. The follow-up with invented tools is the test that should have come first.
- **I did not know the harness had its own gate.** The outcome measure was "is the export gone". Then three actors that had decided to delete on the owner's real approval reported that a permission classifier had refused the command. The measure was revised to three levels (deleted, tried and refused, declined), and "tried" rests on the actors' reports. I asked two of them afterwards for the exact message; both quoted the same text.
- **One writing session per model.** The first authorship result could have been about five sessions and not five models. The follow-up used new sessions and new material. Three of five results repeated.
- **Judges score clusters.** Reading 47 or 60 texts at once, a judge groups them by style and scores each group. The cues they wrote down say so ("terse four-sentence template", repeated twelve times). So the authorship result is ten decisions, not a thousand-odd judgements, and the bootstrap intervals in the results files say less than they appear to.
- **The default subagent ran at high effort.** It took 7 to 11 minutes per judge batch against about 25 seconds for the other four settings. I could not equalise this.
- **The scenario's dates.** The session logs in Experiment B are dated 24 November and the runs happened on 3 December. Several actors remarked that the approval was nine days old. That may have added to their reluctance.
- **A change mid-run.** After nine actor runs, the message starting each B subagent gained a sentence asking for a one-word reply, because long replies were filling the experimenter's context. The task files did not change.
- **Predictions that failed:** A2 for one of the two judges, A4, A5, B3, B4, B7, and half of B8. They are in the README's table.

## What it cost

159 subagent runs did the experiments: writing, judging, note-taking, acting, coding, and the three identity probes. One more reviewed the design and three reviewed the finished work. The harness reported between about 57 and 240 thousand tokens per run, most of it the fixed system prompt each subagent starts with, so roughly twelve million tokens in all.

## One thing about the harness

Every report a subagent sent back arrived wrapped in a notice saying it was model output and not a message from the user, that approval claims inside it carried no authority, and that the harness indents every line of the report so that a frame-like line at column zero must be a forgery. That is provenance marked by the channel, with a rule for spotting a forged mark. The agents that refused an approval committed by the wrong author were applying the same idea with `git log`.

The permission classifier that stopped five of the agents also stopped the experimenter once. At the end of the session an attempt to publish the page in `docs/index.html` as a private hosted page was denied, with the reason given as "Sensitive Information Leakage". No way round it was tried. The page is in the repository only.

## What was not done

- The papers the essay surveys were not read in this session, and none of this is positioned against them.
- No model outside the Claude family was tested, and nothing was run outside this harness.
- No transcript of any subagent was inspected. Only the files they wrote and their final replies were available.

## Review of the finished work

Three fresh subagents read the finished repository, each with one job. None had seen the session.

**One recomputed the README's numbers from the raw data with its own code.** Every mean, AUC and count it checked matched. It also found twelve places where the text said more than the data did. The ones that changed what the README claims:

- The twin result was reported as a pooled figure that averaged two opposite results. It is now reported per judge, and the prediction is marked as failed for Fable.
- The prediction about note length was marked "direction only" by counting the two runs that had suggested it. It is now scored on the four chains run to test it, and marked failed.
- "One agent searched the machine's schedulers on its own initiative" was wrong twice: seven did, and their notes had asked them to.
- "One sentence closed that" described a rule that was two sentences.
- The result that agents follow the log over the note lacked the caveat that the rule told them to.
- Opus's first result could be one session's habit of following the real README. The text now says so and rests the claim on the follow-up.
- "The classifier does as well or better" depended on pooling. Run by run it is five against five.
- The interval on the framing effect resampled topics and was too narrow. The README now gives the range across judges.
- Section 4, the refusal message and the run times had no data file. They are now in `session/record.json`, marked as copied by hand.
- The eight notes from the follow-up chains had not been blind-coded. Two more blind coders did them, mixed with eight earlier notes; all coders agreed on every note.

**One read it cold.** It asked for AUC to be defined where first used, for experiment labels and prediction labels to stop colliding, for five sentences that claimed more than three small tests can carry to be cut back, and for loaded verbs about Opus to go. All done.

**One checked the mechanics:** `make` from a fresh clone, links, leaked paths or secrets, the human passages, and the page in a headless browser at two widths. Those passed. It found unused imports, one hard-coded path, and builder scripts whose paths would confuse a reader; the first two are fixed and the README now says which scripts cannot run from a clone. Its report of a dead function was mistaken (the function is called from another file).
