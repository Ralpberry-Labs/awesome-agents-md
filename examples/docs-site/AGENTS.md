# AGENTS.md

Product documentation site built with Astro Starlight. Content in `src/content/docs/` as MDX.

## Commands
- Dev: `npm run dev`
- Build (also checks internal links): `npm run build`
- Prose lint: `npx vale src/content/docs`

## Writing rules
- Second person ("you"), present tense, active voice.
- One idea per sentence; headings in sentence case.
- Every page has frontmatter `title` and `description` (under 160 characters).
- Code samples must be complete and runnable; mark placeholders as `<YOUR_API_KEY>`.
- UI labels in **bold**, exactly as shown in the product.
- Link to other pages with relative links; never link to `localhost` or staging URLs.
- Screenshots go in `src/assets/` with alt text describing what the reader should notice.

## Before finishing
`npm run build` passes (broken links fail the build) and Vale reports no errors.
