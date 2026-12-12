# Section plan as labeled rows

Done. Each section's plan on the review page is now a labeled list, `<dl class="planned">`, in the same row style as the page plan. It has one row per field:

- **Section**: the number and type in words, as `3: Story`.
- **Goal**
- **Points**: one point per line.
- **Parts**: the part names in words, in order, with repeated runs collapsed, as `Bullet ×3`. `ps` shows as `P.S.`.
- **Tone**
- **Length**: as `About 400 words`.

Each row is left out when the plan lacks that field. `section_html` in `copium/review.py` replaces `section_line`. Nothing else on the page changed.

## Evidence

- `uv run pytest -q` → 148 passed. One earlier run showed 10 failures while another agent was mid-edit on the copy-parts files. A rerun with no changes from me passed everything.
- `test_section_plan_shows_one_labeled_row_per_field_with_points_per_line_and_parts_collapsed` checks each label on its own row, the points split by `<br>`, and `Headline, Bullet ×3, Body copy, Bullet`. It fails against the review page from before this change (`AttributeError: section_html`), and so does the updated row check in `test_original_renders_from_the_record_block_parts_with_plain_labels`.
- [section-plan.png](section-plan.png) shows section 3 of the invented 3,569-word page, served with headless agent-browser. The screenshot shows `P.S.` as `Ps`, because it was taken just before the `P.S.` label fix. The fix is covered by the full test run above.
