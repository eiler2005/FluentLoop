# A recap the learner can save

Give a readable bilingual recap. When sharing the plan manually, return
one copyable [JSON report with the programme](programme.md). Use the
plain-text format below for a recap alone. Do not have the learner import
both versions of the same lesson. Put the date outside the text block. Use Russian
for explanations. Keep each field or example under 160 characters and
omit empty fields. Include 5–7 whole phrases actually practised when
available. Give the Russian meaning after a spaced em dash. Capitalise one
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

Use one concrete goal for tomorrow. When there is no authorised direct
write, say in chat that the learner can reply to `/talk import` in their
private bot chat and save the draft. If the timestamp is omitted, import
uses the local date of submission. On “Без обмена” leave the recap in chat.
If an earlier report may already exist, check `/talk memory` first.

## Only with a separately connected FluentLoop server

If the user enabled writing and a session reference was obtained before
practice, use the actual tool definition of `record_practice_session`.
Include the revised `programme` if supported, with the factual `last_session`
and three future steps. If the connected version cannot accept the plan,
offer the manual JSON report instead of silently losing the programme.
Keep the same reference for this lesson. Supply a reliable end timestamp
with timezone. Separate offered examples from the learner's own uses and
mark hints honestly. A report may include verified-in-conversation checks
only for the server's reviewed targets. Omit unknown checks. Use `other`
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

On a lost response check `get_practice_receipt` with the same reference.
Retry the identical submission once only for `missing`. Say “recorded”
only on a matching receipt. For `pending` ask the learner to review the draft.
Otherwise say delivery is uncertain and check history before reimport.
On an explicit review request with access, use `get_practice_review` for
7 or 30 local days. Report sample sizes and distinguish assisted use,
unaided use, echo, valid alternatives and missing evidence.
