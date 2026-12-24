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
    assert (git_count, len(published['lessons']), len(published['paths'])) in ((15,186,8),(25,196,9),(25,198,10),(25,213,12),(25,228,13),(25,244,13))
    expect(page.locator('#results article')).to_have_count(len(published['paths']), timeout=30000)
    page.locator('a[href="#items"]').click()
    page.locator('select').select_option('mext-i')
    page.locator('input').fill('mext-i-3-i-2')
    page.locator('#results summary').first.press('Enter')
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
    page.goto(BASE+'guides-editor/programming/')
    for variant, expected in [('stars', [2,4]), ('stars-fixed', [1,2,3])]:
        href = page.locator('a[href*="editor.html"][href$="'+variant+'.sb3"]').get_attribute('href')
        editor = context.new_page()
        editor.goto(href, wait_until='domcontentloaded', timeout=90000)
        editor.wait_for_function("()=>window.vm?.runtime?.targets?.some(t=>t.getName()==='星')",timeout=90000)
        cases = [(3, expected)]
        if variant == 'stars-fixed':
            cases.extend([(0, []), (5, [1,2,3,4,5])])
        for limit, answers in cases:
            editor.evaluate("window.vm.greenFlag()")
            editor.wait_for_function("()=>!window.vm.runtime.threads.some(t=>!t.updateMonitor)")
            editor.evaluate("n=>{window.vm.runtime.getTargetForStage().variables.limit.value=n}",limit)
            for _ in range(limit+1):
                editor.evaluate("()=>{window.vm.runtime.startHats('event_whenkeypressed',{KEY_OPTION:'space'})}")
                editor.wait_for_function("()=>!window.vm.runtime.threads.some(t=>!t.updateMonitor)")
            values = editor.evaluate("""()=>{const v=window.vm.runtime.getTargetForStage().variables;
                return [Number(v.score.value),v.log.value.map(Number)]}""")
            print(variant,limit,values,flush=True)
            assert values == [answers[-1] if answers else 0, answers]
        editor.close()
    page.goto(BASE+'guides-state-design/algorithms/')
    page.locator('select').select_option('bubble')
    page.locator('form button').click()
    expect(page.locator('#answer')).to_contain_text('[1,2,3,3]')
    page.locator('#end').click()
    expect(page.locator('#step')).to_contain_text('交換3 ／ 書込6')
    page.locator('select').select_option('binary')
    page.locator('form button').click()
    expect(page.locator('#answer')).to_contain_text('昇順')
    page.locator('#array').fill('[1,2,3,3]')
    page.locator('form button').click()
    page.locator('#end').click()
    expect(page.locator('#step')).to_contain_text('書込0')
    page.goto(BASE+'guides-events/bridge/')
    expect(page.locator('fieldset input').first).to_be_disabled()
    page.locator('[name=device]').fill('測定表の動作確認用')
    for s in page.locator('select').all():
        s.select_option(label='一致')
    expect(page.locator('fieldset input').first).to_be_enabled()
    for field, value in zip(page.locator('fieldset input').all(),[12,10,7,5],strict=True):
        field.fill(f'1 {value} 30')
    page.locator('fieldset button').click()
    expect(page.locator('output')).to_contain_text('2.00倍')
    page.locator('select').first.select_option(label='不一致')
    expect(page.locator('fieldset input').first).to_be_disabled()
    expect(page.locator('output')).to_be_empty()
    browser.close()
