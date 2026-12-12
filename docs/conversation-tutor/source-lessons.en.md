# Turn a clip or a topic into a lesson

[Russian edition](source-lessons.md) · [Programme](programme.en.md) · [Software and services](stack.en.md) · [Architecture](architecture.en.md)

**Try the ten-minute interview.** Watch [05:46–06:24 of the AI habits video](https://www.youtube.com/watch?v=3BFMS3Wirq8&t=346s).
The narrator suggests giving an agent a way to verify a result, such as
showing how a page renders on a phone. Now imagine an automated check caught
a problem before a release. In two sentences, tell a hiring manager what
was happening and what you decided to do first.

## Choose a starting point

| Starting point | First action |
|---|---|
| FluentLoop Tutor 0.4.0 installed | In Dot chat say “English time. AI habits. Use my FluentLoop plan to prepare a ten-minute interview. Wait for my call.” The skill includes a short teaching note. |
| Telegram | Send `/talk lesson` in private. Choose **Text for Dot** and paste the prompt into Dot. The call works without adding cards. Button names here are translations. |
| Another video, article or podcast | Give Dot a short permitted excerpt or your own summary and a timestamp. An inaccessible URL alone cannot establish what the speaker said. |
| A topic | Send `/talk lesson Negotiating a delivery date`, then copy the prompt to Dot. Or ask Dot directly for a fictional role-play. |

A reusable prompt for another source follows. Replace the last line.

> English time. Use my authorised FluentLoop context and prepare ten minutes
> of practice. Choose one situation, one grammar contrast and five useful
> expressions. Let me try first. Update the programme at wrap-up and check
> the receipt if saving is authorised. Wait for my call.
>
> Source excerpt, summary or topic goes here.

With no connection, share selected lines from `/talk brief` and `/talk plan`.
Use the [no-sharing instruction](../../plugins/fluentloop-tutor/skills/english-time/SKILL.md#plan-and-adapt-the-course)
before preparation to skip all service calls. Preparation creates no
practice report, result, placement decision or active vocabulary.

## During the call

| Time | Task | Possible prompt |
|---|---|---|
| 0–1 min | Recall up to three eligible phrases, one at a time. Skip this step with no history. | “What would your decision depend on?” |
| 1–3 min | Explain the key idea to a new colleague. For a topic, give an example. | “What makes a check useful when you delegate work?” |
| 3–8 min | Describe the activity in progress, the interruption and your decision. | “Tell me about a time an automated check caught a release problem.” |
| 8–10 min | Apply the idea to a customer who needs the update today. | “What can you promise the customer today?” |

Dot speaks English throughout, waits and gives at most one correction per
turn. “Wait for done” lets you pause until you say “Done”. “Let's do
shadowing” gives you a short model to repeat. “Back to the conversation”
resumes the interview. On a shorter call keep one retelling and one decision.

### Grammar and expressions

For an IT manager with B1+ grammar and B2 vocabulary, practise **Past
Continuous** for the background and **Past Simple** for the event and your
completed action. Duration alone does not determine the tense. Dot adapts
the challenge using the learner's own context.

<details>
<summary>Open after your first attempt · model and possible sentence stress</summary>

> We were testing the update when the screen froze. I paused the rollout and asked the team to investigate.

| Expression | Meaning |
|---|---|
| set clear acceptance **criteria** | agree on conditions for success |
| run a final **check** | test once more before the decision |
| catch a problem **early** | find a problem before it spreads |
| **pause** the rollout | temporarily stop releasing to more users |
| sign **off** on the release | formally approve the release |

Stress depends on what you want to emphasise. The recap includes only
phrases that came up, with the speaker and the help received.

</details>

## After the call

Say **“Let's wrap up. Save the lesson to FluentLoop and check the receipt.”**
Dot gives a short spoken close and writes a recap in chat. If you see only
a call card, repeat the request in chat for **that same call**.

- `/talk report` opens the most recent lesson by end time, including a draft.
  Review the outcome, grammar, hints, translations, stress and next goal
  when available.
- `/talk report on` requests private notifications for future connected
  reports. Every minute the bot checks for new arrivals. A generic message
  links to that report. `/talk report off` stops notifications and keeps history.
- Approve `pending` drafts in Telegram. `recorded` means the journal accepted
  the report. If delivery is uncertain, check the original receipt and
  `/talk memory` before any manual `/talk import`. A missed notification
  does not establish a failed write.
- `/talk plan` shows the next three steps. On the next local day,
  `/talk brief` selects up to three suitable phrases from the prior eligible
  lesson. Independent attempts, assistance and repetition remain distinct.

## Practise in writing

Open `/talk lesson`, then choose **Add to my lessons** to approve five
expressions and one grammar pattern. Choose **Start lesson** or find it
later in `/lessons`. The 16 exercises cover comprehension, retelling, useful
phrases, grammar, an interview answer and a change of situation. Repeated
approval returns the same lesson. Calling Dot alone cannot add cards or
earn assessed writing credit.

For other topics, ask Dot for a separate anonymous lesson note with examples
for `/upload`. [Review the proposed material](../material-upload-guide.md)
before activation. The `/talk import` conversation report has its own format.

## Extend the conversation

1. [03:07–03:30](https://www.youtube.com/watch?v=3BFMS3Wirq8&t=187s) · Give a project update about an improved brief. Use Past Simple with *spell out the constraints* and *agree on what done looks like*.
2. [08:23–08:51](https://www.youtube.com/watch?v=3BFMS3Wirq8&t=503s) · Negotiate a trial with a vendor offering a generic score. Use indirect questions with *run a pilot* and *agree on a pass mark*.

These are two follow-ups in the Dot skill. Telegram currently offers one
curated pack. Other topics use the separate material review.

## Reuse the template

The [teaching template](../../plugins/fluentloop-tutor/skills/english-time/references/source-lesson.md)
defines the call. The [ai-habits-v1 source](../../src/fluentloop/seeds/talk_lesson_ai_habits.json)
holds the clip reference, paraphrase, questions, phrases and practice.
Version changes need matching skill, routing and test updates. Preserve
existing lessons and add a distinct selection for each new pack. Keep raw
transcripts and personal examples private.

The example uses a learner-supplied transcript. The release scenario and
model answers are original exercises. FluentLoop does not download or
transcribe videos. [Decision and limitations](../adr/0020-source-lessons.md).
