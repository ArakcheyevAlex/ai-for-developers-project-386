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
    expect(card.get_by_role("link", name="Выбрать время")).to_be_visible()
