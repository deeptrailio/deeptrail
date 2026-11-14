# DeepTrail

### Your AI investigator for online profiles.

[DeepTrail](https://deeptrail.io) follows public clues, compares sources, and brings profiles, connections, and activity into an evidence-backed investigation. Explore the relationship network, inspect supporting observations, and distinguish observed findings from inferred connections.

[Website](https://deeptrail.io) · [API documentation](https://deeptrail.io/docs) · [Dashboard](https://deeptrail.io/dashboard) · [Use cases](https://deeptrail.io/use-cases)

## Follow a trail

1. **Start with a clue.** On the website, enter a public profile link, username with its platform, or name with context. Choose Flash or Deep.
2. **Explore the connections.** Follow the investigation map as public-source findings arrive. Open profiles, relationships, and dated activity for context.
3. **Inspect the evidence.** Trace conclusions to supporting sources and review qualifications, conflicting observations, and unresolved questions.

Flash offers fast, comprehensive investigation. Deep provides more extensive exploration and cross-checking. Both keep the same evidence standards; neither guarantees findings or identity certainty.

## Build with the API

Integrate structured online profile investigations into applications, research tools, and agent workflows.

- Start from a supported HTTPS person-profile URL.
- Choose any integer depth from **1–20**, at **one shared credit per level**.
- Submit once, receive a durable job receipt, and follow progress through polling or SSE.
- Retrieve the full Website 2.0 result, including entities, relationships, activity, claims, sources, evidence, coverage, and warnings.
- Recover the same investigation across disconnects without another purchase.

Get an API key from the [dashboard](https://deeptrail.io/dashboard). Keep it server-side and set `DEEPTRAIL_API_KEY` in your environment:

```bash
# Save this key and exact body before submission; reuse both on retry.
curl --request POST 'https://deeptrail.io/api/v1/investigations' \
  --header "Authorization: Bearer $DEEPTRAIL_API_KEY" \
  --header 'Content-Type: application/json' \
  --header 'Idempotency-Key: my-investigation-001' \
  --data '{"input":"https://x.com/example","depth":5}'
```

Replace the placeholder profile with your intended public profile. Save the `202` receipt and use its `statusUrl` or `eventsUrl` to follow that job. API intake is separate from the website's broader starting-point formats.

Read the [complete API reference](GitHub_Organization_API.md) or [online documentation](https://deeptrail.io/docs). A [dependency-free Node.js example](https://deeptrail.io/docs/deeptrail-api.mjs) includes saved requests, idempotent recovery, polling, and streaming.

## Credits that work across web and API

Investigations use a shared credit wallet. A subscription is not a prerequisite: individual credit purchases and valid promotional credits can fund both website and API investigations. Backend authentication, available credits, account restrictions, and applicable limits govern admission. See [current pricing](https://deeptrail.io/pricing) for plans and credit purchases.

## Built for thoughtful investigation

Investigate an online profile, examine a public claim, review your own footprint, or prepare for a potential collaboration. DeepTrail organizes public-source context and evidence; uncertain matches remain uncertain. Review material findings at their sources before relying on them.

[Responsible use](https://deeptrail.io/responsible-use) · [Privacy](https://deeptrail.io/privacy) · [Enterprise](https://enterprise.deeptrail.io)
