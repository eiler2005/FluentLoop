# English with Dot for IT managers

[Russian edition](programme.md) · [Interactive walkthrough](../diagrams/dot-lesson.html#en) · [Teaching instructions](../../plugins/fluentloop-tutor/skills/english-time/SKILL.md) · [Server setup](../runbooks/talk-mcp.md)

**Start with the interview.** When Dot already knows your role, goals and
starting point, the first question comes from the interviewer. There is no
placement exercise. In this example the learner reports B1/B2 overall, B1+
grammar and B2 vocabulary, with B2+ as a goal. Give Dot your own starting
point. It can keep familiar workplace vocabulary while practising a single
grammar pattern at a time.

## Set up the first call

1. Open `/talk teacher` in a private Telegram chat with FluentLoop and copy
   the instructions into Dot. If your Dot has the [English time skill](../../plugins/fluentloop-tutor/skills/english-time/SKILL.md),
   you can use it instead. The teaching package alone has no database connection.
2. If FluentLoop Memory is connected, check your mode with `/talk connect`.
   Ask Dot in chat, “Show my next three sessions from FluentLoop.”
   For manual handoff, share the relevant parts of `/talk brief` and
   `/talk plan`. A starter plan can precede the first report.
   If you have no plan yet, describe your goal in chat.
3. Call Dot and say “English time. Ten minutes. Interview me for an IT
   manager role. Start with a difficult decision I had to make.”

For a first introduction, a single message is enough. “I lead an IT team.
My English is around B1/B2, with B1+ grammar and B2 vocabulary. My goal
is B2+. I want to handle interviews and negotiations without an interpreter.”
Dot can clarify missing information in context, for example “Who do you
usually negotiate with?” Feel free to skip the question. Distinguish your
current role from the job you want. Use fictional projects, dates and people.

## When Memory is already connected

1. In Dot chat, send “English time. Get my FluentLoop context for a
   ten-minute interview about a delayed release. Wait for my call.”
   This prepares one lesson even if the mobile client cannot use tools
   during the call.
2. Call from the same chat and say “Let’s start the interview.” Finish
   with “Let’s wrap up.” If all you see is a call summary, ask Dot in that
   chat to finish the same lesson, write the recap and check the receipt.
3. Expect `recorded` with automatic logging and reviews enabled. A `pending`
   draft needs approval in Telegram. If the receipt is missing, ask Dot
   to check `get_practice_receipt` with the original `session_ref` and look
   in `/talk memory`. Confirm the report is absent before importing a manual
   copy to avoid a duplicate.

## The first lesson

> **Dot** — Tell me about a project that fell behind. What did you do first?
>
> **You** — We were testing the update when we found a problem. I decided to… *[switches to Russian to say “postpone the release”]*
>
> **Dot** — You decided to push the release back. How did you explain that to the customer?

Dot waits, supplies one useful phrase and keeps the interview moving.
*We were testing* sets the scene. *We found* identifies the event.
Dot supplied *push the release back*. Try it independently next time
when negotiating a different deadline.

Dot supplies an English equivalent when you use a Russian word. Grammar
explanations start in English. On request, Dot briefly clarifies the rule
in Russian and immediately returns to English practice.
“Wait for done” asks Dot to wait for “Done” at the end of each turn.
“Normal pace” restores normal timing. Say “Let's do shadowing” to repeat
one or two sentences. With text alone Dot can model sentence stress.
Comments on your actual pronunciation require audible speech.

For a [free discussion (Russian guide)](free-discussion.md), say “English time.
Let’s discuss whether a failed test should always delay a release.” Dot
takes a position you can challenge. For the next 10–15 minutes it selects
5–7 expressions, picks 2–3 to practise and works on one grammar contrast.
Keep talking as long as you like. Say “Finish” for one recap of the whole call.

## A four-week cycle

Say “Build my English plan” and describe your goal. For example, “I want to
explain a difficult decision in a one-minute interview answer and negotiate
a deadline with a client without translation or a script.” This example uses three
ten-minute calls per week. Dot plans the next three sessions, picks one
task for each call and revises the remaining steps after each conversation.
Use the targets below to review your own work. They do not certify a CEFR
level or guarantee advancement in four weeks.

| Week | Three situations | Language to practise | Observable goal |
|---|---|---|---|
| 1. Interview | Introduce yourself → explain a decision → handle a follow-up | Past simple and past continuous, *make a trade-off*, *push the release back* | Tell a 60–90 second story covering the situation, your action and the result. Answer an unexpected question. |
| 2. Team management | Listen to an update → clarify a risk → delegate a task | Questions, modals, *take ownership of*, *follow up on* | Recall two constraints, ask about one missing detail and agree on an owner and deadline. |
| 3. Negotiation | Identify a priority → disagree politely → propose a compromise | Conditionals, *If we reduce the scope, we can…*, *meet halfway* | Offer two options with consequences and secure agreement on a next step. |
| 4. Transfer | Reschedule a personal appointment → negotiate with a supplier → take a fresh interview | Linkers such as *although* and *as a result*, reported speech, earlier phrases | Use a familiar phrase without a cue in two fresh situations and summarise the agreement. |

For listening practice ask Dot to give a two-sentence spoken update and wait
for your summary before showing any text. Note if you needed a replay.
If the task went well, Dot can tighten a deadline. If you needed a cue,
Dot can revisit the same skill in a new role. During the first minute
try two or three available expressions before hearing a model.

## Keep the next session ready

- **In Dot**, say “Show my plan” to see the available programme or “Change
  my goal” to adjust future lessons. “Let's wrap up” closes the lesson.
  After hanging up, type it in the same chat for a written recap. Ask Dot
  to distinguish what you said unaided from prompted attempts and give
  you one next goal.
- **For manual transfer**, ask Dot for one JSON report including `programme`
  after practice. Planning alone stays in chat. Leave out names, audio and
  transcripts. In Telegram reply to
  `/talk import` within 15 minutes. In the draft, open the proposed plan,
  review all three steps and save the report. The [Russian guide](programme.md)
  shows the button labels as they appear in Telegram.
  Check `/talk memory` and `/talk plan`. A plain text recap keeps the prior plan.
- **To start over**, send `/talk plan clear` and confirm that you want to
  hide the plan. Your reports remain in the history. Previous plans stay
  out of future warm-ups. A new lesson report can supply a new plan.
- **With a separately authorised MCP connection**, Dot can retrieve the
  context and send a report directly. `pending` needs review in Telegram.
  `recorded` means the report was accepted. Check the history before
  retrying an uncertain delivery. Do not reimport a saved report.
- **At the end of the week**, compare `/talk review 7` with actual examples.
  How many attempts were unaided? Which needed a model? Which goals still
  need a check? Missing observations are unknown outcomes.

## What comes next

Open `/talk lessons` and choose [one of three video-based situations](source-lessons.en.md).
Start with **AI habits**. Read the text and phrases, then try the rehearsal
before looking at the sample answers. Choose **Select for Dot** and send
“English time. Use my prepared lesson from FluentLoop. Wait for my call.”
With no connection, use **Text for Dot** instead. Call once Dot is ready.

Use `/talk report` to see where you needed help. On another day explain a
decision to your director in **Project update** or agree on a trial with
a vendor in **Negotiation**. Select the card for the new conversation.

## How the components work together

```mermaid
flowchart TB
    A["Role, stated level and goals"] --> D["Dot · next three sessions"]
    D --> V["Call · one task"]
    V --> R["Dot · analysis and revised plan"]
    R -->|"Manual transfer"| T["Private Telegram · /talk import"]
    T -->|"After acceptance"| F[("FluentLoop · records and plan")]
    R -.->|"Optional · MCP with write access"| F
    F -->|"Warm-up and next steps, manually or via MCP"| D
```

Dot designs, teaches and analyses the conversation. FluentLoop stores accepted
reports, selects material and returns the latest eligible plan. The full
monthly outline stays with Dot. This flow needs no Qwen call. It leaves
`/study` and assessed progress unchanged. Only the learner verifies mistakes.
To skip every FluentLoop tool call for this lesson, give Dot the
[no-sharing instruction](../../plugins/fluentloop-tutor/skills/english-time/SKILL.md#plan-and-adapt-the-course)
before preparation.

The [optional MCP server](../runbooks/talk-mcp.md) defaults to off. It needs
an OAuth issuer, private transport and a grant approved via `/talk connect`.
Verify chat access, in-call tools and post-call delivery separately before
assuming that your device supports automatic transfers. Revoke the grant
with `/talk disconnect`.

[Example JSON report with a plan](../../plugins/fluentloop-tutor/skills/english-time/references/programme.md) ·
[Architecture](../architecture.md) · [Privacy and deletion](../../SECURITY.md)
