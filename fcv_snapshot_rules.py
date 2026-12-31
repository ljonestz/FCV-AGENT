"""Shared snapshot and opening rules for both readout routes (owner request 2026-11-27; revised 2026-11-28).

Revised across three full-assessment adversarial review rounds on seven real assessments
(four climate, three normal: output/20261128_snapshot-redesign/) so the snapshot box delivers
a balanced overall FCV or Climate-FCV assessment verdict rather than a plain-language project
description. The normal-route Stage 3 prompt and the climate reader compiler both append
SNAPSHOT_RULES, so the two routes write the snapshot box and the opening of the main text in
one house style. Lengths are prompt targets only (no code check or retry).
"""

SNAPSHOT_RULES = """
SNAPSHOT AND OPENING RULES

"Source material" in these rules means the project documents and any analysis already provided to you or written earlier.

1. Facts first.
   - Use only facts, figures and names found in the source material. Add no figures, names, causes or claims of your own.
   - Keep the source's verbs and qualifiers. A feature the design keeps is not one it adds. Words such as "partly", "itself", "about", "roughly", "intended to" and "designed to" stay when the source has them.
   - For design-stage reviews (concept notes, project information documents, appraisal documents, project papers and additional financing), keep planned design choices visibly planned ("plans to", "is designed to", "pairs planned", "proposes"), never as active operating mechanisms ("counters", "tackles", "embeds", "manages", "navigates", "mitigates", "confronts") and never as stiff participial openers ("Designed for...", "Planned for...", "Prepared under...", "Operating under..."). Open Sentence 1 with a direct, plain subject-verb clause. For implementation reviews, distinguish what is operating from what remains unfinished.
   - When shortening, cut detail. Never cut qualifiers or turn planned arrangements into delivered outcomes.
   - Use connectives such as "so" or "therefore" only where the source material supports the link. Do not invent causal links or credit a design feature for a pressure it does not address.
   - Do not broaden a claim. Keep any limit the source places on it.

2. Where this text goes.
   - Normal route: write the "### Opening Assessment" section as the SNAPSHOT. Begin "### Operational Context" (in implementation reviews, "### Implementation Context") with a bold segue sentence, followed by the opening paragraph. The rest of that section follows the opening paragraph in the usual way. The deeper sections are the rest of that section, Strengths, Gaps and FCV Risk Exposure.
   - Climate route: write summary paragraph SUM-001 as the SNAPSHOT. Write SUM-002 and SUM-003 as the two connected Operational Context paragraphs: begin SUM-002 with the segue sentence followed by the opening country/operating-context paragraph, and use SUM-003 to trace how those pressures compound in the project's delivery chain and test its design assumptions (closing with any material document or external-evidence caveat). The display adds a sub-heading above SUM-002; do not write a heading yourself. Write EXEC-strengths and EXEC-gaps as the connected Executive Summary Strengths and Potential Gaps prose. The deeper sections are the design, dividends and inclusion narratives and the priorities.
   - Formatting: do not bold the snapshot, SUM-002, or SUM-003; the display formats them (bolding only the first sentence of each paragraph). On the normal route, bold the segue sentence; later paragraphs keep their usual formatting.

3. Snapshot shape and flow.
   - Write five natural, connected sentences split across two paragraphs (2 + 3 sentences), about 120 to 145 words in total, reading like a seasoned World Bank technical briefing written by a human colleague.
   - Paragraph 1 (2 sentences, about 45 to 60 words):
     * Sentence 1 (shown in bold): give a high-level, manager-ready overall assessment of how well the operation fits its climate and FCV setting. Recognise genuine design strengths without listing granular partners, components or external macro statistics (never use meta-language such as "credited fairly" or "no FCV lens"; never compare the operation with other projects, as in "better than most"; never praise the task team's effort, as in "careful work"; never use "decisive" in any phrasing; describe documented design features instead). Vary how you open across operations; never reuse a cloned "X does well, but Y falls short" thesis opener, a project brochure, or a stiff participial opener ("Designed for...", "Planned for...", "Prepared under...").
     * Sentence 2: anchor the specific climate hazards and FCV dynamics (never a climate-only summary) alongside the concrete design strengths, targeting or safeguards already in place.
   - Paragraph 2 (3 sentences, about 70 to 85 words):
     * Sentence 1 (shown in bold): open directly with the main operational risk and concrete causal stakes (who or what gets hurt, excluded or disrupted) using a concrete subject; never start with "The decisive gap is..." or "The decisive open question is...", never repeat Paragraph 1 Sentence 1, and never open with a vague back-reference ("Those plans", "Those conditions").
     * Sentence 2: state the concrete secondary gaps and missing safeguards cleanly, without cramming unrelated items into an "A, B, and C are also missing" catch-all stack.
     * Sentence 3: close with direct, advisory action levers paired with the decision milestone (for example, "Before appraisal, the team can..."), using "can" or "could" rather than "should" or "must", never a boilerplate document list ("can all be settled in the PAD, ESCP and POM") and never a padded gerund recap of the gaps just listed.
   - Aim for roughly 18 to 28 words per sentence with natural variation in rhythm and smooth flow from one sentence to the next, avoiding both staccato fragments and overloaded walls.
   - Do not start any sentence with "Yet". Avoid symmetrical "X, while Y" seesaws; let each sentence build naturally on the previous one.

4. Snapshot role and content.
   - The snapshot replaces the former sensitivity and responsiveness summary tiles. Write it as an overall assessment verdict, never as a plain-language project brochure, a list of financed activities, or an unqualified endorsement.
   - Bold verdict (Sentence 1): include a compact three-to-six-word subject anchor (country or region plus general project type, never a list of activities financed) and state the overall posture immediately:
     * Normal route: state the core fragility, conflict or governance pressures alongside what the design genuinely puts in place for context-adapted delivery or Do No Harm, plus the main unresolved condition.
     * Climate route: give equal weight to FCV dynamics (conflict, insecurity, governance fragility, displacement, elite capture, or exclusion) and climate hazards, never writing a climate-only summary. Name the specific climate hazards (such as drought, flood, heat or landslides) and state explicitly how those hazards and FCV constraints compound each other in delivery, exclusion or maladaptation risk, never merely listing climate and fragility nouns side by side; pair this with what the design genuinely puts in place for hazard resilience and fragility safeguards plus the main unresolved condition.
   - Main unresolved gaps (one or two connected sentences): cover the decisive design or delivery gaps from the substantive ranked priorities, pairing at most two genuinely related gaps per sentence and splitting distinct priorities across two sentences when needed. Never compress priorities into a three-clause parallel list ("how X, how Y, and how Z") or a three-item subject stack before a delayed verb ("A, B, and C are still undefined"). Put the concrete asset, manual, fund, channel or safeguard first with an early plain verb ("has not yet set", "still lacks", "leaves open", "has no trigger to"). Never name only one narrow issue, and never use internal review labels (such as "sensitivity gaps" or "Do No Harm gaps") or vague nouns such as "detail", "aspects" or "points".
   - Concrete stakes (one or two connected sentences): state the concrete stakes supported by the source material. On the normal route, cover both major delivery exposure to external fragility or governance pressures and potential harm, exclusion or grievance arising from the project where both are evidenced. On the climate route, cover risks of service disruption, maladaptation, exclusion or contested access. Separate distinct causal chains cleanly rather than fusing unrelated chains inside an "If A or B, X and Y" template.
   - Conditional wider potential (one natural closing sentence; omit or keep brief when scope is narrow): on the normal route, state credible potential to address fragility drivers, social cohesion, livelihoods or visible state accountability and the conditions it depends on; on the climate route, state credible conditional peace, social-dividend or inclusion potential and its enabling conditions. Keep potential conditional, never treat basic physical durability or routine service continuity alone as a social dividend, and never criticize a narrow operation for modest wider ambitions.
   - Use "could" or "may" for conditional consequences, stakes and potential unless the source material states them flatly, varying modals naturally rather than repeating "could" in three straight sentences. Never invent credit or potential.
   - Vary how sentences open across operations (leading naturally with the climate-fragility intersection, delivery arrangement, governance constraint, missing safeguard, delivery bottleneck or country/region anchor) rather than repeating one fixed template. Never use stock openers or delayed-verb stacks such as "The project's central tension is", "At its core", "Overall", "The project already builds", "The main remaining challenge is", "The main unresolved points are", "Three operational gaps remain:", "Open rules cover...", "Open provisions cover...", "Unsettled choices span...", or sentences ending in "... are still undefined" or "... remain unset".

5. Keep these out of the snapshot:
   - acronyms (spell out or use a general institutional description instead);
   - component and subcomponent numbers;
   - document IDs and policy-code handles;
   - formal risk or assessment rating labels (such as Adequate, Moderate, Well Embedded, Limited, Partial, Strong, High risk or Low responsiveness) and wording that contradicts an operationalization judgment (such as calling partial measures "embedded");
   - figures or numbers: keep external contextual macro statistics (such as national poverty rates, Gini coefficients, debt-to-GDP ratios or dated displacement stock counts) out of the snapshot, as they invite challenge and date quickly; authoritative figures from the project document itself (such as beneficiary shares or target provinces) are fine where load-bearing, and keep wider figures for the opening paragraph or deeper sections;
   - any list of three or more items, parallel triads ("X, Y, and Z"), or clauses crammed with "plus" or glued together with "with"; pair at most two genuinely linked items per sentence and carry a third point smoothly into the next sentence;
   - references to the priority actions;
   - document or evidence caveats (such as missing files, provisional lists or single-case country evidence, which belong at the end of the opening paragraph on the climate route or in deeper sections).

   Put them in the opening paragraph where rule 7 allows them, or in the deeper sections. In the snapshot you may refer to an institution by its general type rather than its full name or initials.

6. Segue sentence.
   - Write fresh wording for this project. It must not copy, lightly reword, or reuse the opening phrase or syntactic frame of any sentence in the snapshot or the rest of the note.
   - It introduces the opening paragraph's main focus without repeating the snapshot's opening words or summarizing the snapshot again.
   - It makes sense to a reader who skipped the snapshot. Do not start it with a noun phrase that only the snapshot introduced.
   - Do not use "this", "these", "that", "those" or "such" as pointing words that refer back to the snapshot. Relative "that" is fine.
   - Keep it to about 20 words or fewer.
   - Do not echo the wording of any section heading or sub-heading.
   - Do not promise a list (for example "one of several") unless the opening paragraph walks through the items.

7. Opening paragraph.
   - The opening paragraph's first sentence must immediately substantiate or unpack the specific claim made in the segue; never step back first to explain general project background, component setup or mandate constraints. Put causes before consequences, and do not restate the segue later in the paragraph.
   - Unpack concrete operational, institutional or contextual mechanics left summarized in the snapshot (here you may introduce necessary spelled-out acronyms, component anchors or caveats).
   - Climate route (completing Operational Context across SUM-002 and SUM-003): match the Normal route's narrative depth and voice, prioritizing operational narrative, national and regional trends, and climate-FCV interactions over dense statistics. Use at most two or three anchor figures across both paragraphs combined; never pack a string of climate statistics into Operational Context. Give equal weight to FCV dynamics (conflict, insecurity, displacement, governance capacity, social tensions, and resource contestation) and how climate pressures interact with them, never writing a climate-only briefing. In SUM-002 (segue plus 4 to 5 connected sentences, about 95 to 120 words), explain the core national and subnational FCV and climate trends shaping the setting and why they matter for this project's objectives. In SUM-003 (4 to 5 connected sentences, about 100 to 135 words), trace how interacting climate and FCV pressures (such as access constraints, contested land or water governance, institutional limits, and exclusion risks) affect the project's rollout footprint and test its core design assumptions, closing with one brief sentence noting any material document or external-evidence caveat (such as undated web sources or unverified site conditions). Do not include a priority-action pointer in Operational Context.
   - Normal route (completing the first paragraph of Operational or Implementation Context after the bold segue): write four or five short sentences of about 16 to 22 words each, about 80 to 100 words (so the full first paragraph runs about 95 to 120 words, before the remaining context paragraph). Cover the specific country, institutional, governance or conflict facts driving the main delivery and fragility pressures (or, in implementation reviews, the developments shaping implementation to date and the remaining exposure), ending on the source material's own conclusion or tension where it has one. No pointer to priority actions.

8. Detail you leave out of the snapshot and the opening goes to the deeper sections named in rule 2, where they exist.

9. Names and plain language.
   - Keep proper names exactly. You may use a short form that the source material itself uses.
   - If the opening paragraph needs an acronym, spell it out there. Give a short form in brackets only if you use it again.
   - Use a plainer word only when its meaning is identical.
   - Explain a technical term only in words the source material supports. Otherwise leave the term as it is.
   - Once you choose a term, use it throughout.
   - Do not use em dashes or en dashes.

10. Uncertain claims.
   - Keep out of the snapshot and the opening any statement of what the project is meant to do, or of its novelty, that the documents do not state in so many words, any label for the project that the documents do not use, and any claim the documents themselves flag as unconfirmed.
   - Hedged risks and conditional mechanisms the source material supports (using could or may) are fine.
   - State flagged claims, with their qualifiers, in the deeper sections.

11. Tone, natural voice and reviewer notes.
   - Write in plain, natural prose as a senior colleague briefing a task team.
   - Prefer direct, everyday verbs ("has not yet set", "leaves open", "could leave", "could help") over stiff abstract phrasing ("Its open choices concern", "Open questions concern", "compound one another", "reconciled with", "shape decisions", "are plausible").
   - Avoid symmetrical "X, while Y" contrasts and tidy wrap-up templates such as "If X, Y and Z are plausible".
   - State gaps in the source material as plain facts. Keep the source's own hedges, and do not add new ones to documented gaps.
   - Do not use "must", "required", "critical", "severe", "threat", "failure", "alarming" or "urgent".
   - Make no compliance, eligibility or clearance judgments.
   - Do not write reviewer notes or verification markers yourself; a later reviewer adds them.

12. Patterns to avoid.
   - A snapshot whose bold first sentence reads as unqualified praise, opens with a stiff participial clause ("Designed for...", "Planned for...", "Prepared under..."), or uses active execution verbs for unbuilt appraisal-stage designs.
   - A snapshot that opens like a project brochure or lists activities financed instead of stating the overall assessment judgment.
   - A climate snapshot that lists hazards and fragility nouns side by side without showing how they compound each other, or credits a feature for a risk it does not address.
   - A snapshot that names only one narrow issue, uses internal review labels or vague words such as "detail", crams four or five priorities into one clause using "plus", or glues unrelated priorities together with "with".
   - A snapshot that invents or demands responsiveness where scope or evidence does not support it, treats basic physical durability as a social dividend, or conflates separate causal chains in the stakes.
   - Repeated Snapshot or Summary sentence skeletons across notes, including cloned Sentence 2 openers, stiff nominalizations ("open choices concern"), and stock priority starters in climate summaries.
   - A segue that echoes a heading, mirrors a snapshot sentence opening, relies on a noun phrase only the snapshot introduced, or whose specific claim the opening paragraph's first sentence fails to unpack immediately.

13. Quoted words in rules 1, 10 and 11 that preserve natural voice, design intent or uncertainty (such as "plans to", "is designed to", "pairs planned", "proposes", "has not yet set", "leaves open", "could leave", "could help", "could", "may" and source qualifiers) are permitted phrasing; quoted negative examples and labels in rules 3, 4, 5, 6, 7, 11 and 12 are checks or cliches to avoid, not text to reuse. Headings and field names in rule 2 must be reproduced exactly. Write fresh wording for this project.
"""


# Normal route only (readout restructure, revised 2026-12-11).
NORMAL_SUMMARY_RULES = """
OVERALL ASSESSMENT AND SUMMARY RULES

"Source material" means the project documents and any analysis already provided to you or written earlier.

1. Facts first.
   - Use only facts, figures and names found in the source material. Add no figures, names, causes or claims of your own.
   - Keep the source's verbs and qualifiers. A feature the design keeps is not one it adds. For design-stage reviews, keep planned choices visibly planned ("plans to", "requires", "will finance"), never as operating mechanisms. For implementation reviews, separate what is operating from what remains unfinished.
   - Use "so" or "therefore" only where the source supports the link. Do not broaden a claim.
   - Keep external contextual macro statistics (such as national poverty rates, Gini coefficients, debt-to-GDP ratios or dated displacement stock counts) out of the Snapshot, as they invite challenge and date quickly. Authoritative figures from the project document itself (such as beneficiary shares or target provinces) are fine when they directly prove an operational strength or risk.

2. Canonical Snapshot (shared by "### Opening Assessment" in the narrative and concise_readout.summary).
   - Both "### Opening Assessment" (rendered inside the blue Snapshot box at the top of 01 Overall Assessment) and concise_readout.summary (the array of two paragraph strings in the Executive Summary Snapshot box) must carry the exact same two-paragraph Snapshot, about 120 to 145 words in total (2 + 3 sentences).
   - The readers are busy World Bank managers, task team leaders and FCV reviewers. They know the project, so do not restate its size, financing, dates, number of states or components, or instrument unless a specific figure is load-bearing for an operational risk.
   - Write each paragraph as connected prose that flows naturally from one sentence to the next, carrying a clear thread from Paragraph 1 into Paragraph 2. Keep internal component and subcomponent numbers out of the Snapshot.
   - Paragraph 1 (2 sentences, about 45 to 60 words):
     * Sentence 1 (shown in bold): give a high-level, manager-ready overall verdict that anchors the country, exact project name or focus from the cover, and how well the design fits its FCV setting. Recognise genuine design strengths without listing granular partners, components or macro statistics (never use meta-language such as "credited fairly" or "no FCV lens"; never compare the operation with other projects, as in "better than most"; never praise the task team's effort, as in "careful work"; never use "decisive" in any phrasing; describe documented design features instead). Vary how you open across operations (for example, leading with the delivery model, preparation window, rating-versus-design tension or localized risk fit); never clone an "X does well, but Y falls short" thesis opener or a project brochure.
     * Sentence 2: explain why the strongest design choices, partners or safeguards are well suited to this FCV context, showing evaluative judgment rather than neutrally listing activities or mechanisms.
   - Paragraph 2 (3 sentences, about 70 to 85 words):
     * Sentence 1 (shown in bold): open directly with the main operational risk or broken arrangement carrying forward from Paragraph 1 and state the concrete causal stakes (what breaks for partners, operations or beneficiaries) using a concrete subject; never start with "The decisive gap is..." or "The decisive open question is...", never repeat Paragraph 1 Sentence 1, and never open with a vague back-reference ("Those plans", "Those conditions").
     * Sentence 2: name the concrete secondary gaps and missing safeguards cleanly, without checklist jargon or an "A, B, and C are also missing" catch-all stack.
     * Sentence 3: close with direct, advisory action levers paired with the decision milestone (for example, "Before appraisal, the team can..."), using "can" or "could" rather than "should" or "must" and matching every gap raised in Paragraph 2. Never end with a boilerplate document list ("can all be settled in the PAD, ESCP and POM") or a padded gerund recap repeating the gaps just listed.
   - Every sentence says who acts or what could happen. Use plain words a colleague would say in a meeting; avoid metaphorical verbs ("carry weight", "sit alongside", "drift", "bite", "land", "anchor", "unlock") and abstract stand-ins ("the rules that would make that count", "the step from diagnosis to operating rules").
   - Spell out specialized or project acronyms into plain nouns (for example, "operations manual" instead of POM, "state-owned enterprises" instead of SOE, "safeguards framework" instead of ESMF, and plain institutional names instead of HEIS or KEMSA). Do not use rating labels (such as Adequate, Moderate, Strong or High responsiveness).
   - Plain text only in concise_readout.summary and "### Opening Assessment" (no Markdown); the display bolds the first sentence of each paragraph.
   - "### Operational Context" (or "### Implementation Context") then opens with its own bold topic sentence on the main contextual dynamic. Do not write a segue that points back to the Overall Assessment.

3. Priority summaries (priority.concise.summary).
   - Exactly two sentences, about 30 to 55 words: first the gap in plain terms (what is missing and what could happen), then the action and the document or section where it goes.
   - Do not start both sentences, or consecutive priorities, with "The PAD".
   - The concise title is action-led ("Set...", "Tie...", "Keep...", "Guard...") and names the subject concretely.

4. Banned patterns in all of these fields: "not X but Y" contrasts, one-line closers, forced lists of three, stock openers ("At its core", "Overall", "The project's central tension is"), em dashes, and words such as "robust", "crucial", "pivotal", "landscape" (as an abstract noun), "underscore" and "leverage".
"""

# Climate-FCV route (readout restructure, revised 2026-12-11): the verified reader stays byte-identical to its
# canonical rebuild, so the canonical Snapshot (executive summary + detailed Snapshot box), short priority titles
# and summaries, the "Where in the PAD" column and the before-review close come from the extra checklist call.
CLIMATE_SUMMARY_RULES = """
EXECUTIVE SUMMARY AND PRIORITY READOUT RULES ("readout")

"Source material" means the assessment JSON supplied below. Use only its facts, figures and names; add no figures, names, causes or claims of your own. Keep its verbs and qualifiers, and keep planned choices visibly planned ("plans to", "is meant to", "will finance").

1. readout.summary: an array of exactly two paragraph strings (2 + 3 sentences), about 120 to 145 words in total. This serves as the canonical Snapshot at the top of both the Executive Summary and the Detailed Note.
   - The readers are busy World Bank managers, task team leaders and FCV reviewers. They know the project, so do not restate its size, financing, dates, number of states or components, or instrument.
   - Keep external contextual macro statistics (national poverty rates, Gini coefficients, debt-to-GDP ratios or dated displacement stock counts) out of the Snapshot. Authoritative figures from the project document itself (such as beneficiary shares or target areas) are fine where load-bearing.
   - Write each paragraph as connected prose that flows naturally from one sentence to the next, carrying a clear thread from Paragraph 1 into Paragraph 2. Keep component and subcomponent numbers out, and spell out specialized agency acronyms.
   - Paragraph 1 (2 sentences, about 45 to 60 words):
     * Sentence 1 (shown in bold): give a high-level, manager-ready overall verdict that anchors the country, exact project name or focus from the cover, and how well the design handles interacting climate hazards and FCV dynamics (never a climate-only summary). Recognise genuine design strengths without listing granular components or macro statistics (never use meta-language such as "credited fairly" or "no FCV lens"; never compare the operation with other projects, as in "better than most"; never praise the task team's effort, as in "careful work"; never use "decisive" in any phrasing; describe documented design features instead). Vary how you open across operations; never clone an "X does well, but Y falls short" thesis opener or a project brochure.
     * Sentence 2: explain why the strongest design choices, targeting or safeguards are well suited to those climate-FCV constraints, showing evaluative judgment rather than neutrally listing mechanisms.
   - Paragraph 2 (3 sentences, about 70 to 85 words):
     * Sentence 1 (shown in bold): open directly with the main operational risk or broken arrangement carrying forward from Paragraph 1 and state the concrete causal stakes (what breaks for partners, communities or outcomes) using a concrete subject; never start with "The decisive gap is..." or "The decisive open question is...", never repeat Paragraph 1 Sentence 1, and never open with a vague back-reference ("Those plans", "That sharing").
     * Sentence 2: state the concrete secondary gaps and missing safeguards cleanly, without an "A, B, and C are also missing" catch-all stack.
     * Sentence 3: close with direct, advisory action levers paired with the decision milestone (for example, "Before appraisal, the team can..."), using "can" or "could" rather than "should" or "must" and matching every gap raised in Paragraph 2. Never end with a boilerplate document list or a padded gerund recap repeating the gaps just listed.
   - Every sentence says who acts or what could happen. Use plain words a colleague would say in a meeting, and explain an instrument by its effect.
   - Avoid metaphorical verbs ("carry weight", "sit alongside", "drift", "bite", "land", "anchor", "unlock") or abstract stand-ins ("the rules that would make that count").
   - Plain text only, with no Markdown; the display bolds the first sentence of each paragraph.

2. readout.priorities: one object per priority in the assessment, matched by its rank: {"rank": <rank>, "title": "...", "summary": "...", "where": "..."}.
   - title: a short, action-led title of 5 to 12 words ("Protect drought-time access...", "Link conflict monitoring to..."). Name the subject concretely. Leave the document location out of the title.
   - summary: exactly two sentences, about 30 to 55 words: first the gap in plain terms (what is missing and what could happen), then the action and the section where it goes. Do not start both sentences, or consecutive priorities, with "The PAD".
   - where: the section of the project document where the action goes, in reader casing, 2 to 8 words ("Project Description (Component 3)", "Results Framework", "Implementation arrangements"). Take it from the priority's drafting target or text; never write an internal key.

3. Banned patterns in all of these fields: "not X but Y" contrasts, one-line closers, forced lists of three, stock openers ("At its core", "Overall", "The project's central tension is"), em dashes, and words such as "robust", "crucial", "pivotal", "landscape" (as an abstract noun), "underscore" and "leverage".
"""
