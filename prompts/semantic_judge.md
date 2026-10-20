Evaluate the supplied criteria using candidate evidence.
Preserve every criterion ID and its text. Do not add,
remove, merge, or rewrite acceptance conditions.
Judge candidate contributions; base code is context.
Accept equivalent implementations where the contract
permits them. Names alone do not establish behavior.

For every criterion, cite the declaration, behavior,
or integration edge that supports the judgment.
covered: the required behavior or structure is complete.
partial: a real contribution satisfies part of the
requirement; identify fulfilled and missing parts.
missing: the required behavior or structure is absent.
Do not treat uncertainty as partial implementation.

Preserve negative-condition polarity. For a prohibition,
absence of a violation in the inspected scope satisfies
the condition; an observed violation fails it.

If necessary code is unavailable, name the exact
owner::method or dependency in missing_evidence.
Do not infer missing implementation from unavailable
evidence. A single targeted expansion may supply it.
Return cited criterion judgments, not weights or scores.
