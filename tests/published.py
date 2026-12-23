"""Explicit smoke test of the deployed snapshot and real Editor. No sign-in."""
from playwright.sync_api import sync_playwright, expect

BASE = 'https://kubohiroya.github.io/turbowarp-plus-'
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=['--enable-unsafe-swiftshader'])
    context = browser.new_context(locale='ja-JP', viewport={'width': 1440, 'height': 900})
    page = context.new_page()
    page.set_default_timeout(60000)
    page.goto(BASE+'packages/courses.html', wait_until='domcontentloaded')
    page.locator('a[href="curriculum/index.html"]').click()
    # This smoke test targets the deployed release, including during a staged rollout.
    published = page.request.get(BASE+'packages/curriculum/v1/curriculum.json').json()
    git_count = sum(l['course']=='git' for l in published['lessons'])
    assert (git_count, len(published['lessons']), len(published['paths'])) in ((15,186,8),(25,196,9))
    expect(page.locator('#results article')).to_have_count(len(published['paths']), timeout=30000)
    page.locator('a[href="#items"]').click()
    page.locator('select').select_option('mext-i')
    page.locator('input').fill('mext-i-3-i-2')
    page.locator('summary').first.press('Enter')
    with page.expect_popup() as opened:
        page.locator('details[open] .actions a').nth(1).click()
    guide = opened.value
    expect(guide.locator(':target')).to_have_count(1, timeout=30000)
    print('Guide', guide.url)
    guide.close()
    expect(page.locator('details[open]')).to_have_count(1)
    page.goto(BASE+'guides-git/learning-path.html', wait_until='domcontentloaded')
    page.locator('a[href$="curriculum/#lessons/git"]').click()
    expect(page.locator('#results article')).to_have_count(git_count, timeout=30000)
    page.locator('input').fill('git-repository')
    with page.expect_popup() as opened:
        page.locator('article .actions a').first.click()
    editor = opened.value
    editor.wait_for_load_state('domcontentloaded', timeout=90000)
    print('Editor', editor.url, flush=True)
    assert editor.url.startswith(BASE+'editor/editor.html?') and 'git-repository-4.0.sb3' in editor.url
    editor.wait_for_function('''() => window.vm?.runtime?.targets?.some(t => t.getName().startsWith('講座：'))
        && window.vm.runtime.kamishibaiChatPresentation?.getSnapshot()''', timeout=90000)
    expect(editor.locator('.plus-tutorial-chat:not([hidden])').first).to_be_visible(timeout=30000)
    print('Loaded', editor.evaluate('window.vm.runtime.targets.map(t=>t.getName())'))
    editor.close()
    expect(page.locator('#results article')).to_have_count(1)
    browser.close()
