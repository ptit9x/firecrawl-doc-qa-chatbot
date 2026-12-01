# Demo run — 2026-12-01

- **Crawler backend that actually ran:** local shim (httpx + readability + markdownify) — Docker is unavailable on this VM and the self-hosted Firecrawl stack's dependencies (Redis etc.) are not installed, so real Firecrawl could not run here. See README.md.
- **Corpus:** MDN Temporal docs section — 20 pages crawled, 181 chunks indexed (BM25).
- **Answer mode:** extractive (no LLM key set).
- **Outputs below are verbatim** from `app/ask.py`.

---

## Q1: What is Temporal in JavaScript and can you use it with the new operator?

```
A [extractive]: You cannot use it with the new operator or invoke the Temporal object as a function. You cannot use it with the new operator or invoke the Temporal.Now object as a function. You cannot use it with the new operator or invoke the Intl object as a function. You can read the Representing dates & times guide for the Temporal object, and the Temporal cookbook for snippets that implement common use cases including how to migrate from Date to Temporal . In the end, the best solution is to build a new API from scratch, which is what Temporal is. An instant can be interpreted in a time zone which is the system time zone Temporal.Now.timeZoneId by default in the same fashion as Temporal.Instant.prototype.toZonedDateTimeISO .
Sources:
  - https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Temporal
  - https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Temporal/Now
  - https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Intl
  - https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Temporal/ZonedDateTime/from
```

**Verdict: RIGHT on the key fact.** The direct answer is correct and comes first: Temporal is not a constructor — you cannot use it with `new` or call it as a function (verbatim from the MDN overview page). Noise: the same sentence repeated for `Temporal.Now` and `Intl` (sibling pages share the boilerplate), and the trailing sentences drift off-topic. Extractive stitching, not composition — an LLM key would clean this up.

## Q2: What is the difference between Temporal.PlainDate and Temporal.ZonedDateTime?

```
A [extractive]: A ZonedDateTime functions as a bridge between an exact time and a wall-clock time: it simultaneously represents an instant in history like a Temporal.Instant and a local, wall-clock time like a Temporal.PlainDateTime . ZonedDateTime is the only Temporal class that is time zone-aware. The addition of a time zone makes ZonedDateTime objects have important behavior differences from Temporal.PlainDateTime objects. You can also get different parts of the date and time, using Temporal.Now.plainDateISO , Temporal.Now.plainTimeISO , and Temporal.Now.plainDateTimeISO . For example, if the computer is set to the time zone "America/New\ York", Temporal.Now.zonedDateTimeISO returns a zoned date-time like: 2021-08-01T10:40:12.345-04:00 America/New York . In this case, Temporal.Now.plainTimeISO would return the time part of this zoned date-time: 10:40:12.345 .
Sources:
  - https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Temporal
  - https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Temporal/ZonedDateTime
  - https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Temporal/ZonedDateTime/from
  - https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Temporal/Now
```

**Verdict: MOSTLY RIGHT.** The ZonedDateTime side is nailed — "bridge between an exact time and a wall-clock time" and "the only Temporal class that is time zone-aware" are exactly MDN's characterization, and they carry the contrast. Weakness: no retrieved sentence states PlainDate's side crisply (a date with no time and no time zone), so the "difference" is implied rather than stated. Nothing in the answer is false or unsupported.

## Q3: How do I create a Temporal.Instant from epoch milliseconds?

```
A [extractive]: Temporal.Instant.fromEpochMilliseconds epochMilliseconds A new Temporal.Instant object representing the instant in time specified by epochMilliseconds . const instant = Temporal.Instant.fromEpochMilliseconds 0 ; console.log instant.toString ; // 1970-01-01T00:00:00Z const vostok1Liftoff = Temporal.Instant.fromEpochMilliseconds -275248380000 ; console.log vostok1Liftoff.toString ; // 1961-04-12T06:07:00Z const sts1Liftoff = Temporal.Instant.fromEpochMilliseconds 355924804000 ; console.log sts1Liftoff.toString ; // 1981-04-12T12:00:04Z You can convert from Date to Temporal.Instant using the Date.prototype.toTemporalInstant method, which should be preferred over other methods such as Temporal.Instant.fromEpochMilliseconds because the former involves less user code and may be more optimized. You can also convert from Temporal.Instant to Date using its epoch milliseconds, such as new Date instant.epochMilliseconds . They both encapsulate a single point in time, but Temporal.Instant is more precise because it stores nanoseconds rather than milliseconds. Temporal.Instant also avoids pitfalls of Date because it does not assume any calendar or time zone information—if you want to read any date or time information such as year or month, you need to convert it to a Temporal.ZonedDateTime first, using toZonedDateTimeISO .
Sources:
  - https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Temporal/Instant/fromEpochMilliseconds
  - https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Temporal/Instant
  - https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Date
```

**Verdict: RIGHT.** The top source is the exact `fromEpochMilliseconds` page, the answer surfaces the method signature and MDN's own worked examples (epoch 0 → `1970-01-01T00:00:00Z`, Vostok 1 liftoff). Formatting caveat: code samples lose their parentheses/formatting in extractive mode because punctuation is stripped during sentence cleaning — the content is correct, the typography is not pretty.
