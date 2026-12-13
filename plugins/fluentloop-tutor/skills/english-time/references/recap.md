# A recap the learner can save

Give a readable bilingual recap. When sharing the plan manually, return
one copyable [JSON report with the programme](programme.md). Use the
plain-text format below for a recap alone. Do not have the learner import
both versions of the same lesson. Put the date outside the text block. Use Russian
for explanations. Keep each field or example under 160 characters and
omit empty fields. Select 5–7 whole phrases actually practised when available,
up to seven across the entire lesson. Use fewer on a short call. Include
useful early attempts and later retrieval. Leave unused targets out.
Give the Russian meaning after a spaced em dash. Capitalise one
stressed word per phrase. Each supplied or requested item repeats the exact
English text in the list. Use `|` to separate items. Give up to three distinct
corrections, each from a different learner turn. Exclude uncertain audio,
mere stylistic alternatives, the teacher's own examples and requests for
translation from this list. Never include a transcript, personal names,
identifiers, URLs or company details.

A short fictional example follows. Replace it with actual lesson evidence.

```text
Тема: Изменение бронирования
Получилось: Сам попросил другой номер. Для вопроса о выезде понадобилась подсказка.
Фразы:
Could I switch ROOMS? — Можно поменять номер?
Could I check out LATER? — Можно выехать позже?
С помощью: Could I check out LATER?
Было: It depends of the price → It depends on the price
Цель: Ask for a change and give one reason without a cue.
Повторить: Could I check out LATER? | Could I switch ROOMS?
```

Give one self-contained `next_goal` for the next call, such as making a
concession about a different decision without a sentence starter.
On “Без обмена” leave the recap in chat. Otherwise, when there is no
authorised direct write, explain how to reply to `/talk import` in private
Telegram and save the draft. If the timestamp is omitted, import uses
the local date of submission. If an earlier report may already exist,
have the learner check `/talk memory` first.

## Only with a separately connected FluentLoop server

If the user enabled writing and this lesson has its original reference,
use the actual tool definition of `record_practice_session`.
Include the revised `programme` if supported, with three future steps
and an optional `last_session` per [programme compatibility](programme.md).
If the connected version cannot accept the plan,
offer the manual JSON report instead of silently losing the programme.
Keep the same reference for this lesson. At an immediate live finish, if
the tool makes `ended_at` optional and no reliable clock is available,
omit that field so the server fixes the time. For a delayed delivery use
the actual end timestamp with timezone. Never guess. After a successful
write use the matching receipt, show the result and the private journal
command. Separate offered examples from the learner's own uses and
mark hints honestly. Keep identical chunk text once. Describe a move from
prompted to independent use in `success` when supported by a later attempt.
Include up to three distinct `checks` only for actual attempts at reviewed
targets. A valid paraphrase can be an `alternative` in checks. Repeating
a model is an `echo`. Omit unknown checks. Use `other`
for an unmapped correction, `style` or `unclear` when applicable.
Do not promote mistakes or add vocabulary for the learner.

Before delivery, check each attested English chunk has its Russian meaning
in `ru` and a short stress cue in `stress` copied from that exact phrase.
Give a stress model, never a pronunciation rating from text. Mark the
speaker, result and help for each item. Use `revisit` for up to three
exact chunk texts worth eliciting without a cue next time, prioritising
assisted attempts. An example in preparation is not evidence. Keep one
short grammar contrast in the written recap and use the programme's
actual grammar code for the session. Do not make up extra report fields.

## Recover after a call

Keep “Без обмена” local. With permission, use the following steps for a
follow-up, repeated finish or lost response.

1. Locate the original lesson in this chat. Check `get_practice_receipt`
   with its original `session_ref` before any recovery write. Never ask
   the learner to paste a reference. A weekly review, a silent Telegram
   chat or a call card cannot tell you whether this report was received.
2. On `recorded`, say “Сохранено в FluentLoop”. On `pending`, say
   “Черновик в FluentLoop” and point to “Сохранить отчёт” in the matching
   draft. In both cases stop writing. The latest is in `/talk report`,
   and `/talk memory` lists reports by date and topic. Never claim the
   Telegram notification arrived just because the journal has the report.
   The learner can opt in to future private buttons via `/talk report on`.
3. On `missing`, report the gap. A request to check alone stops here.
   For an authorised finish or request to save, if nothing was submitted
   and actual practice is available, submit the recap once with the
   original reference and reliable end time. After a lost response, check
   the receipt first and retry the identical submission once only for
   `missing`. Keep the original timestamp. Report the resulting status.
4. If the reference is absent, expired, disputed or the result remains
   uncertain, do not guess a timestamp or retry blindly. Check the matching
   date and topic in `/talk memory` before manual import. If absent and the
   lesson evidence is available, give one copyable recap for `/talk import`.
   If the lesson itself is missing, ask for the written recap or a few
   anonymised attempts, including where help was needed. Never reconstruct
   a performance from a topic, the programme or earlier sessions.

On an explicit review request with access, use `get_practice_review` for
7 or 30 local days. Report sample sizes and distinguish assisted use,
unaided use, echo, valid alternatives and missing evidence.
