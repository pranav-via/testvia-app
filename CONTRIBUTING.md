# Contributing to the Uighur Genocide Timeline

This document provides guidance for adding events and sources to the timeline.

## Philosophy

This timeline aims to provide a well-sourced, chronological record of events related to the human rights situation of Uyghurs and other Muslim minorities in Xinjiang, China. Our goal is:

- To document events with factual accuracy and proper attribution
- To cite authoritative, verifiable sources
- To maintain a neutral tone—claims are attributed to their sources
- To enable readers to verify information for themselves

## Adding an Event

### Event Structure

Each event in `data/timeline.json` should follow this schema:

```json
{
    "id": "event-YYYY-name",
    "date": "YYYY-MM-DD",
    "title": "Event Title",
    "summary": "One to three sentences describing the event.",
    "location": "City, Region or location type",
    "impactLevel": "high" | "medium" | "low",
    "tags": ["relevant-tag", "another-tag"],
    "citations": ["source-id-1", "source-id-2"]
}
```

### Required Fields

- **id**: Unique identifier (use format `event-YYYY-short-description`)
- **date**: ISO format date (YYYY-MM-DD). If only a date is known, use that day. If only month/year is known, use the first of the month and note in summary.
- **title**: Concise, descriptive headline
- **summary**: Factual description. Use attribution (e.g., "According to X...")
- **citations**: Array of source IDs that document this event

### Optional Fields

- **location**: Geographic location where the event occurred
- **impactLevel**: Assessment of historical significance (`high`/`medium`/`low`)
- **tags**: For filtering. See "Tag Guidelines" below

### Date Convention

When the exact date is unknown:
- If only the month is known: Use the first day of the month (e.g., "2021-03-01" for March 2021)
- Note the uncertainty in the summary (e.g., "In March 2021, an event occurred...")

### Tone Guidelines

- Use factual, neutral language
- Attribute claims: "According to Human Rights Watch..." rather than statements of fact
- Avoid speculative language
- Use past tense for completed events

## Tag Guidelines

Tags help users filter the timeline by topic. Use these tags where applicable:

| Tag | When to Use |
|-----|-------------|
| `violence` | Physical violence, ethnic conflict |
| `precursor` | Events before 2014 that set the stage for later policies |
| `security` | Security policy, police, or security officials |
| `policy` | Government policies, regulations, laws |
| `leadership` | Leadership changes, appointments |
| `legal` | Legal determinations, court decisions, motions |
| `religious-persecution` | Restrictions on religious practice or cultural suppression |
| `detention` | Detention camps, imprisonments, forced disappearances |
| `surveillance` | Surveillance systems, biometric data collection, technology |
| `technology` | Use of technology in control or surveillance |
| `cultural-erasure` | Destruction of cultural sites, language restrictions |
| `family-separation` | Separation of families, children from parents |
| `forced-birth-control` | Birth control, sterilization, population control |
| `population-control` | Demographic engineering, population `forced-birth-control` |
| `human-rights-violations` | General human rights abuses |
| `forced-labor` | Forced labor, labor transfer programs |
| `economic` | Economic policies, supply chains, business implications |
| `international-response` | International government or NGO responses |
| `diplomatic` | Diplomatic actions, statements, boycotts |
| `sanctions` | Economic sanctions, visa sanctions, trade restrictions |
| `reporting` | Publication of reports, investigations, journalism |
| `evidence` | Evidence revealing events (leaks, documents) |
| `infrastructure` | Physical infrastructure construction (camps, facilities) |

## Adding Sources

### Source Structure

Each source in `data/sources.json` should follow:

```json
{
    "id": "short-identifier-YYYY",
    "type": "Report" | "Book" | "Journal Article" | "News Investigation" | "UN Report" | "Government Statement" | "NGO" "Report" | "Academic" | "Other",
    "title": "Full Source Title",
    "author": "Author Name or Organization",
    "publisher": "Publisher Name",
    "year": "YYYY",
    "url": "https://stable-link-to-document",
    "accessed": "YYYY-MM-DD"
}
```

### Required Fields

- **id**: Unique identifier (use format short-name-year)
- **type**: Source type
- **title**: Full title
- **year**: Publication date

### Recommended Fields

- **author**: For authored works
- **publisher**: Publishing organization
- **url**: Stable link to source. For web sources: use landing page or PDF with persistent URL
- **accessed**: Date accessed (for web sources)

### Source Quality

Prioritize sources with these characteristics:
1. **Primary sources**: Government documents, official statements
2. **Established organizations**: UN bodies, recognized human rights organizations, major news organizations
3. **Peer review**: Academic journal articles, university press books
4. **Independent verification**: Multiple independent sources when possible
5. **Stability**: Permanent or long-term availability of links

## Citation Requirements

- Each event must have at least **one citation**
- **2-3 citations** are recommended for significant events
- Use the most authoritative source(s) available
- When possible, cite corroborating sources

## Formatting and Review

- JSON files must be valid JSON
- All source IDs referenced in events must exist in sources.json
- Events should be in chronological order (JSON array order)
- Review for typographical errors before submitting

## Questions

For questions about contributing, please review existing entries and sources as examples. Follow established patterns for consistency.