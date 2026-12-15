# RankOps documentation migration

This branch replaces Docsio hosting with an independent HTML-first documentation website.

## Cloudflare Pages setup

- Repository: dosmonc/docsio
- Production branch: use only after review and testing
- Build command: \`python3 -m pip install -r requirements.txt && python3 cloudflare-build.py\`
- Build output directory: \`dist\`
- Root directory: leave blank
- Environment: Python 3.11+ recommended
- Production custom domain after preview checks: \`docs.rankops.net\`

The build uses all existing Markdown docs in \`docs/\` and curated updates from \`migration/overrides.json\`. Each article becomes server-rendered static HTML. No framework runtime or JavaScript is required to read article text.

## Why the URLs stay the same

A source file such as \`docs/getting-started/three-layer-method.md\` is emitted as
\`dist/docs/getting-started/three-layer-method.html\`, which Cloudflare Pages serves at
\`/docs/getting-started/three-layer-method\`. The legacy Docsio paths in source links therefore remain usable.

New content pages include current services, agency partners and measurement research. Legacy technical articles retain their old slugs with a visible notice if not yet editorially refreshed. Do not delete them merely because their messaging needs an update.

## Release checklist

1. Deploy this branch as a *preview* Pages project, without replacing \`docs.rankops.net\`.
2. Verify every URL listed in \`dist/sitemap.xml\`, including the old citation-linked method pages.
3. Spot-check the old technical articles for dated platform assertions. Curated pages take priority, but this migration is not a claim that every old article has been independently revalidated.
4. Confirm mobile navigation, search, internal links, JSON-LD and robots.txt.
5. Compare old URLs in Search Console and available backlink data against new pages. Add 301 redirects for any route not represented in the repository.
6. Only then move the \`docs.rankops.net\` DNS/custom domain to the new Pages project. Keep a rollback path.
7. Do not create competing canonical pages on Docsio after the switch. Monitor crawl, indexing and AI citations.

## Important limitations

- Cloudflare Pages hosting and DNS cutover are **not** performed by this repository branch.
- Build checks do not prove search rankings, AI citations or recommendations.
- The older docs contain historical claims; the new pages correct the primary positioning and measurement language, but an editorial pass on remaining legacy pages is still advised.
- Confidential client audits, internal code and partner negotiations are not included.
