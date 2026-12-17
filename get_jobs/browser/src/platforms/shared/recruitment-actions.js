const DEFAULT_TIMEOUT = 15_000;
const DEFAULT_SCROLL_DISTANCE = 720;
const DEFAULT_MAX_SCROLLS = 1;
const MAX_STAGNANT_SCROLLS = 2;

const text = async (scope, selectors) => {
  for (const selector of selectors) {
    const target = scope.locator(selector).first();
    if (await target.count() === 0) continue;
    const value = await target.textContent().catch(() => null);
    if (value?.trim()) return value.trim();
  }
  return '';
};

const attribute = async (scope, selectors, name) => {
  for (const selector of selectors) {
    const target = scope.locator(selector).first();
    if (await target.count() === 0) continue;
    const value = await target.getAttribute(name).catch(() => null);
    if (value) return value;
  }
  return '';
};

export const queryString = (baseUrl, values) => {
  const url = new URL(baseUrl);
  Object.entries(values).forEach(([key, value]) => {
    const valuesToAppend = Array.isArray(value) ? value : [value];
    valuesToAppend.filter(Boolean).forEach((item) => url.searchParams.append(key, String(item)));
  });
  return url.toString();
};

export const createRecruitmentActions = (definition) => {
  const requireAuthenticated = async (page) => {
    const authenticated = await definition.authenticated(page).catch(() => false);
    if (!authenticated) throw new Error('AUTHENTICATION_REQUIRED');
  };

  const actions = {
    async sessionStatus({ page }) {
      const authenticated = await definition.authenticated(page).catch(() => false);
      return {
        authenticated,
        currentUrl: page.url(),
        recoveryAction: authenticated ? null : 'OPEN_LOGIN_SESSION',
      };
    },

    async searchJobs(context, input) {
      const { page } = context;
      await requireAuthenticated(page);
      if (definition.searchJobs) return definition.searchJobs(page, input, context);
      const search = input.search || { keyword: '', cityCode: '' };
      const url = definition.buildSearchUrl(search, input.filters || {});
      await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45_000 });
      await requireAuthenticated(page);
      await page.locator(definition.card).first()
        .waitFor({ state: 'visible', timeout: DEFAULT_TIMEOUT })
        .catch(() => null);
      return { searchUrl: url, currentUrl: page.url(), sideEffect: false };
    },

    async collectVisibleJobs(context, input = {}) {
      const { page } = context;
      await requireAuthenticated(page);
      if (definition.collectVisibleJobs) return definition.collectVisibleJobs(page, input, context);
      const cards = page.locator(definition.card);
      const count = Math.min(await cards.count(), input.limit ?? 100);
      const jobs = [];
      for (let index = 0; index < count; index += 1) {
        jobs.push(await readCard(cards.nth(index), definition, page.url()));
      }
      const uniqueJobs = [...new Map(jobs.map(job=>[job.platformJobId || job.href,job])).values()];
      return { jobs: uniqueJobs, discovered: uniqueJobs.length, sideEffect: false };
    },

  }; return actions;
};
export async function readCard(card, definition, sourceUrl) {
  const href = await attribute(card, definition.fields.href, 'href');
  const absoluteHref = href ? new URL(href, sourceUrl).toString() : '';
  return {
    platformJobId: await attribute(card, definition.fields.id, 'data-job-id') || definition.jobId(absoluteHref),
    title: await text(card, definition.fields.title),
    company: await text(card, definition.fields.company),
    city: await text(card, definition.fields.city),
    salary: await text(card, definition.fields.salary),
    description: await text(card, definition.fields.description),
    href: absoluteHref,
  };
}

export const idFromUrl = (href) => {
  if (!href) return '';
  const url = new URL(href);
  return url.searchParams.get('jobId') || url.pathname.split('/').filter(Boolean).at(-1)?.replace(/\.html$/, '') || '';
};
