from playwright.sync_api import Page, expect


def test_booking(page: Page) -> None:
    page.goto("/admin/meetings")
    page.get_by_label("Идентификатор").fill("consultation")
    page.get_by_label("Название").fill("Консультация")
    page.get_by_label("Описание").fill("Обсудим ваш проект")
    page.get_by_label("Длительность в минутах").fill("30")
    page.get_by_role("button", name="Создать тип встречи").click()
    expect(page.get_by_role("article")).to_contain_text("Консультация")

    page.goto("/")
    page.get_by_role("link", name="Записаться на звонок").click()
    card = page.get_by_role("article")
    expect(card).to_contain_text("Консультация")
    expect(card).to_contain_text("Обсудим ваш проект")
    expect(card).to_contain_text("30 мин")
    card.get_by_role("link", name="Выбрать время").click()
    expect(page.get_by_text("Время московское", exact=False)).to_be_visible()
    day = page.get_by_role("article").nth(1)
    date = day.get_by_role("heading").inner_text()
    day.get_by_role("link", name="09:30").click()
    expect(page.get_by_role("heading", level=1)).to_have_text("Консультация")
    expect(page.get_by_role("heading", level=2)).to_have_text(f"{date} · 09:30–10:00")
