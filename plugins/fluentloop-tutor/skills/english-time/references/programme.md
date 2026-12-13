# Carry the speaking plan into the next call

Use Dot's reasoning and the permitted conversation history to design the next
three calls. Give the learner short, concrete descriptions. Use the codes below
only when exchanging a report. A plan belongs to a completed practice session.
A request to see or change a plan alone stays in chat until actual practice.

## Read and revise

1. Read the latest available `programme` from `get_practice_context` or a
   pasted `/talk plan`. Use `/talk brief` for the warm-up. If no plan exists,
   use the learner's stated level, situation and goals. Skip placement tests.
   Missing information can remain unknown. Respect declined questions.
2. Let current requests override the queue. Open a discussion with a view
   on the chosen topic or an interview in character. Work towards a result
   that can be heard, such as acknowledging an objection while defending a
   decision. A change of subject alone leaves long-term goals intact.
3. At wrap-up, record the actual task in `last_session` only when known.
   Keep the same starting point unless the learner supplies a correction.
   End with one concrete `next_goal` aligned to the first of three upcoming
   tasks. If help was needed, change the setting and remove the hint next time.
4. Save once with the report. On the next authorised read, prefer the returned
   plan over stale memory. After a draft, check whether it has been accepted.
   A missing plan does not justify recreating disputed or deleted information.

## Values for programme

- `role` is the learner's broad role. Use `unknown`, `it_manager`,
  `product_manager`, `project_manager`, `engineer`, `manager` or `other`.
- `goals` contains one to three distinct priorities chosen from `general`,
  `it`, `interviews`, `negotiations`, `leadership` and `meetings`. Use a
  goal grounded in the request. Omit the plan if no goal is known.
- `starting_level` and `target_level` each use `unknown`, `A1`, `A2`, `B1`,
  `B1+`, `B1/B2`, `B2`, `B2+`, `C1` or `C2`. Set `level_source` to
  `provided` if the learner supplied any starting, grammar or vocabulary
  level. Otherwise set it to `unknown`. A target alone does not count.
  Include `grammar_level` and `vocabulary_level` separately only if supplied,
  using the same level codes. Never infer either from the other.
- `next_sessions` contains exactly three upcoming steps. Each has one value
  for each of the following fields.
  - `scenario` can be `discussion`, `everyday`, `interview`, `negotiation`, `standup`,
    `one_on_one`, `incident`, `project_update`, `technical_design` or `feedback`.
  - `skill` can be `introduce`, `explain`, `clarify`, `tell_story`, `compare`,
    `persuade`, `disagree`, `delegate` or `summarise`.
  - `grammar` can be `questions`, `past_simple`, `past_continuous`,
    `present_perfect`, `articles`, `prepositions`, `modals`, `conditionals`,
    `passive`, `reported_speech`, `future_forms` or `linkers`.
- Optional `last_session` has the same three fields plus `outcome`. Use
  `unaided` only for an independent response, `assisted` for use with help,
  `needs_help` if unresolved, `echo` for repetition, `skipped` for a skipped
  task and `unknown` when evidence is insufficient. None awards mastery.
- When the tool supports it, also include `last_session.challenge` for the
  main task actually attempted. Use `support` for a deliberately simplified
  task, `core` for the current target or `stretch` for one added demand
  (+1). Omit when unknown. A difficult task can have a successful outcome
  with help. Never infer challenge from hints, topic, duration or CEFR.
  Leave this field out of future tasks and older schemas.

For free discussion, keep a short neutral subject in `topic`. For example,
summarising conflicting results with *although* can use `discussion`,
`summarise` and `linkers`. Record the outcome of that specific attempt.
For connected delivery use `discussion` only if the server advertises it
in the context, tool description or scenario enum. An open object schema
alone gives no such assurance. On older servers, use `everyday` only when
it fits, otherwise omit the optional `last_session` and describe the actual
result in `success`. Keep the programme and plan three compatible future
tasks that practise the same skills. If the server cannot take a programme
at all, follow the [manual fallback](recap.md).

## Manual import example

This fictional learner explicitly supplied the profile below. Never assign
these defaults to someone else. The abbreviated example contains one real
practice detail. For a full call include the available phrases, translations,
stress and relevant corrections from [the recap](recap.md). Give one JSON
block under 4,000 characters for Telegram. Omit the session reference. For
an earlier lesson supply a reliable ISO timestamp with offset in `ended_at`.
Never infer a time or speaker. Ask the learner to reply to `/talk import`
with the JSON and choose “Сохранить отчёт”. Verify through `/talk plan`.
Plain text alone preserves the previous saved plan.

```json
{
  "topic": "IT manager interview",
  "success": "С подсказкой объяснил, почему перенесли релиз.",
  "chunks": [
    {"text": "We moved the release back a week.", "ru": "Мы перенесли релиз на неделю.", "stress": "back", "speaker": "learner", "help": "supplied", "result": "used"}
  ],
  "revisit": ["We moved the release back a week."],
  "next_goal": "Summarise the previous project decision and its result without a cue.",
  "programme": {
    "role": "it_manager",
    "goals": ["it", "interviews", "negotiations"],
    "starting_level": "B1/B2",
    "level_source": "provided",
    "grammar_level": "B1+",
    "vocabulary_level": "B2",
    "target_level": "B2+",
    "last_session": {"scenario": "interview", "skill": "tell_story", "grammar": "past_simple", "outcome": "assisted"},
    "next_sessions": [
      {"scenario": "project_update", "skill": "summarise", "grammar": "past_simple"},
      {"scenario": "negotiation", "skill": "persuade", "grammar": "conditionals"},
      {"scenario": "one_on_one", "skill": "delegate", "grammar": "modals"}
    ]
  }
}
```
