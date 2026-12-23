import flet as ft

def build_main_menu(page: ft.Page, on_local_play, on_online_create, on_online_join, room_input: ft.TextField, menu_status: ft.Text):
    """Отрисовывает главное меню и подменю онлайн-игры."""

    def show_online_sub_menu(e=None):
        menu_status.value = ""
        page.controls.clear()
        page.add(
            ft.Icon(ft.Icons.PUBLIC, size=56, color="#829769"),
            ft.Text("ИГРАТЬ ОНЛАЙН", size=26, weight=ft.FontWeight.BOLD, color="white"),
            ft.Container(height=15),
            ft.Button(
                content="Создать комнату",
                icon=ft.Icons.ADD_CIRCLE_OUTLINE,
                width=260,
                height=50,
                bgcolor="#829769",
                color="white",
                on_click=on_online_create,
            ),
            ft.Container(height=12),
            ft.Row(
                controls=[
                    room_input,
                    ft.Button(
                        content="Войти",
                        height=48,
                        bgcolor="#3C3934",
                        color="white",
                        on_click=on_online_join,
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            ft.Container(height=10),
            menu_status,
            ft.Container(height=10),
            ft.Button(
                content="← Назад в меню",
                width=260,
                height=42,
                bgcolor="#2E2B28",
                color="#A09E9B",
                on_click=show_root_menu,
            ),
        )
        page.update()

    def show_root_menu(e=None):
        menu_status.value = ""
        page.controls.clear()
        page.add(
            ft.Icon(ft.Icons.SPORTS_ESPORTS, size=64, color="#BACA44"),
            ft.Text("ШАХМАТЫ", size=32, weight=ft.FontWeight.BOLD, color="white"),
            ft.Text("Классическая игра с чатом и реакциями", size=13, color="#A09E9B"),
            ft.Container(height=25),
            ft.Button(
                content="Играть",
                icon=ft.Icons.PLAY_ARROW,
                width=260,
                height=54,
                bgcolor="#829769",
                color="white",
                on_click=on_local_play,
            ),
            ft.Container(height=12),
            ft.Button(
                content="Играть онлайн",
                icon=ft.Icons.WIFI,
                width=260,
                height=54,
                bgcolor="#3C3934",
                color="white",
                on_click=show_online_sub_menu,
            ),
        )
        page.update()

    show_root_menu()
