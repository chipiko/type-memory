import pygame
import sys
import random
from dataclasses import dataclass

# -----------------------------
# Typing Memory Game (Pygame)
# One-file: main.py
#
# FIX: When in Letters mode, typing 'M' or 'R' must NOT trigger Mode/Restart.
# Solution:
#   - Plain R/M shortcuts work ONLY in MENU or GAMEOVER.
#   - Global shortcuts available anytime are Ctrl+R (Restart) and Ctrl+M (Mode).
# -----------------------------

# Game states
MENU = "menu"
SHOW = "show"
INPUT = "input"
FEEDBACK = "feedback"
GAMEOVER = "gameover"


@dataclass
class Button:
    rect: pygame.Rect
    text: str

    def draw(self, surf, font, bg, fg, border, hover=False):
        color = (
            min(bg[0] + 20, 255),
            min(bg[1] + 20, 255),
            min(bg[2] + 20, 255),
        ) if hover else bg

        pygame.draw.rect(surf, color, self.rect, border_radius=14)
        pygame.draw.rect(surf, border, self.rect, width=2, border_radius=14)

        label = font.render(self.text, True, fg)
        surf.blit(
            label,
            (self.rect.centerx - label.get_width() // 2,
             self.rect.centery - label.get_height() // 2),
        )

    def hit(self, pos):
        return self.rect.collidepoint(pos)


def clamp(x, a, b):
    return max(a, min(b, x))


def draw_text(surf, text, font, color, x, y):
    img = font.render(text, True, color)
    surf.blit(img, (x, y))
    return img.get_rect(topleft=(x, y))


def draw_center(surf, text, font, color, center):
    img = font.render(text, True, color)
    rect = img.get_rect(center=center)
    surf.blit(img, rect)
    return rect


def format_sequence(seq):
    return " ".join(seq)


def build_sequence(length, charset):
    return [random.choice(charset) for _ in range(length)]


def normalize_typed(s: str):
    return "".join(ch for ch in s if ch != " ").upper()


def main():
    pygame.init()
    pygame.display.set_caption("Typing Memory Game (pygame)")
    screen = pygame.display.set_mode((1000, 650))
    clock = pygame.time.Clock()

    # Start capturing TEXTINPUT (pygame 2+)
    pygame.key.start_text_input()

    # Colors
    BG = (18, 20, 26)
    PANEL = (28, 31, 40)
    PANEL2 = (23, 26, 34)
    BORDER = (60, 66, 80)
    WHITE = (240, 242, 248)
    MUTED = (170, 178, 196)
    GOOD = (46, 170, 110)
    BAD = (220, 80, 80)
    ACCENT = (80, 140, 240)

    # Fonts
    font_title = pygame.font.SysFont(None, 54)
    font_big = pygame.font.SysFont(None, 46)
    font_mid = pygame.font.SysFont(None, 32)
    font_small = pygame.font.SysFont(None, 22)

    # UI layout
    panel = pygame.Rect(40, 40, 920, 560)
    inner = panel.inflate(-40, -40)

    btn_start = Button(pygame.Rect(40, 610, 200, 32), "Start (Space)")
    btn_restart = Button(pygame.Rect(260, 610, 220, 32), "Restart (Ctrl+R)")
    btn_mode = Button(pygame.Rect(500, 610, 240, 32), "Mode (Ctrl+M)")
    btn_quit = Button(pygame.Rect(760, 610, 200, 32), "Quit (Esc)")

    # Game variables
    state = MENU
    level = 1
    score = 0
    lives = 3

    # Modes
    mode_digits_only = True
    charset_digits = list("0123456789")
    charset_full = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")

    sequence = []
    typed = ""

    # Timers
    show_timer = 0.0
    show_duration = 2.5
    input_timer = 0.0
    input_limit = 10.0
    feedback_timer = 0.0
    feedback_duration = 1.2

    # Hint
    hint_used = False
    hint_flash = 0.0

    # Cursor blink
    caret_time = 0.0
    caret_on = True

    # Prevent Space repeating
    space_lock = False

    def current_charset():
        return charset_digits if mode_digits_only else charset_full

    def compute_level_params(lvl, seq_len):
        dur_show = clamp(1.4 + seq_len * 0.35 - (lvl - 1) * 0.08, 1.0, 4.0)
        dur_input = clamp(4.5 + seq_len * 1.25 - (lvl - 1) * 0.15, 4.0, 20.0)
        return dur_show, dur_input

    def start_level(lvl):
        nonlocal state, sequence, typed, show_timer, input_timer
        nonlocal show_duration, input_limit, hint_used, hint_flash

        typed = ""
        hint_used = False
        hint_flash = 0.0

        seq_len = 3 + (lvl - 1)
        seq_len = clamp(seq_len, 3, 15)

        sequence = build_sequence(seq_len, current_charset())
        show_duration, input_limit = compute_level_params(lvl, seq_len)

        show_timer = 0.0
        input_timer = 0.0
        state = SHOW

    def go_menu():
        nonlocal state, typed
        state = MENU
        typed = ""

    def reset_game():
        nonlocal level, score, lives, state, typed
        level = 1
        score = 0
        lives = 3
        state = MENU
        typed = ""

    def toggle_mode():
        nonlocal mode_digits_only
        mode_digits_only = not mode_digits_only
        reset_game()

    def set_feedback(ok: bool):
        nonlocal state, feedback_timer, feedback_duration
        state = FEEDBACK
        feedback_timer = 0.0
        feedback_duration = 1.1 if ok else 1.5

    go_menu()

    running = True
    while running:
        dt = clock.tick(60) / 1000.0

        caret_time += dt
        if caret_time >= 0.5:
            caret_time = 0.0
            caret_on = not caret_on

        mouse = pygame.mouse.get_pos()
        click = False

        # Update Space lock
        keys_now = pygame.key.get_pressed()
        if not keys_now[pygame.K_SPACE]:
            space_lock = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                click = True

            elif event.type == pygame.KEYDOWN:
                mods = pygame.key.get_mods()

                # Quit
                if event.key == pygame.K_ESCAPE:
                    running = False

                # Global SAFE shortcuts (do not conflict with typing):
                if (mods & pygame.KMOD_CTRL) and event.key == pygame.K_r:
                    reset_game()
                    continue

                if (mods & pygame.KMOD_CTRL) and event.key == pygame.K_m:
                    toggle_mode()
                    continue

                # Plain R/M ONLY in MENU or GAMEOVER (so typing 'R'/'M' doesn't break gameplay)
                if state in (MENU, GAMEOVER):
                    if event.key == pygame.K_r:
                        reset_game()
                        continue
                    if event.key == pygame.K_m:
                        toggle_mode()
                        continue

                # Space behavior:
                # - In MENU: start
                # - In other states: go to menu
                if event.key == pygame.K_SPACE and not space_lock:
                    space_lock = True
                    if state == MENU:
                        start_level(level)
                    else:
                        go_menu()
                    continue

                # INPUT editing keys
                if state == INPUT:
                    if event.key == pygame.K_BACKSPACE:
                        typed = typed[:-1]
                    elif event.key == pygame.K_RETURN:
                        ok = normalize_typed(typed) == normalize_typed("".join(sequence))
                        if ok:
                            time_left = max(0.0, input_limit - input_timer)
                            score += 100 + int(time_left * 10)
                            set_feedback(True)
                        else:
                            lives -= 1
                            set_feedback(False)
                    elif event.key == pygame.K_h and not hint_used:
                        hint_used = True
                        hint_flash = 1.0
                        score = max(0, score - 30)

            elif event.type == pygame.TEXTINPUT:
                # Only handle typed characters here (so letters like M/R are safe)
                if state == INPUT:
                    incoming = event.text
                    for ch in incoming:
                        up = ch.upper()
                        if up in current_charset():
                            typed += up

                    need = len(sequence)
                    if len(normalize_typed(typed)) >= need:
                        typed = normalize_typed(typed)[:need]
                        ok = normalize_typed(typed) == normalize_typed("".join(sequence))
                        if ok:
                            time_left = max(0.0, input_limit - input_timer)
                            score += 100 + int(time_left * 10)
                            set_feedback(True)
                        else:
                            lives -= 1
                            set_feedback(False)

        # Mouse click handling
        if click:
            if btn_quit.hit(mouse):
                running = False
            elif btn_restart.hit(mouse):
                reset_game()
            elif btn_mode.hit(mouse):
                toggle_mode()
            elif btn_start.hit(mouse):
                if state == MENU:
                    start_level(level)
                else:
                    go_menu()

        # Update timers/state transitions
        if state == SHOW:
            show_timer += dt
            if show_timer >= show_duration:
                state = INPUT
                input_timer = 0.0
                typed = ""

        elif state == INPUT:
            input_timer += dt
            if hint_flash > 0.0:
                hint_flash = max(0.0, hint_flash - dt)

            if input_timer >= input_limit:
                lives -= 1
                set_feedback(False)

        elif state == FEEDBACK:
            feedback_timer += dt
            if feedback_timer >= feedback_duration:
                if lives <= 0:
                    state = GAMEOVER
                else:
                    last_ok = normalize_typed(typed) == normalize_typed("".join(sequence))
                    if last_ok:
                        level += 1
                    start_level(level)

        # Render
        screen.fill(BG)
        pygame.draw.rect(screen, PANEL, panel, border_radius=22)
        pygame.draw.rect(screen, BORDER, panel, width=2, border_radius=22)

        mode_text = "Digits Only" if mode_digits_only else "Letters+Digits"
        draw_text(
            screen,
            f"Level: {level}    Score: {score}    Lives: {lives}    Mode: {mode_text}",
            font_small, MUTED, panel.x + 20, panel.y + 16
        )

        if state == MENU:
            draw_center(screen, "Typing Memory Game", font_title, WHITE, (panel.centerx, panel.y + 120))
            draw_center(screen, "You will see a sequence → it disappears → type the same sequence.",
                        font_mid, MUTED, (panel.centerx, panel.y + 185))
            draw_center(screen, "Press Space or click Start to begin.",
                        font_mid, WHITE, (panel.centerx, panel.y + 235))
            draw_center(screen, "Menu shortcuts: R = Restart, M = Mode",
                        font_small, MUTED, (panel.centerx, panel.y + 280))
            draw_center(screen, "Anytime: Ctrl+R = Restart, Ctrl+M = Mode, Esc = Quit",
                        font_small, MUTED, (panel.centerx, panel.y + 315))
            draw_center(screen, "In-game Space returns to Menu (safe, doesn't affect typing).",
                        font_small, MUTED, (panel.centerx, panel.y + 345))

        else:
            box = pygame.Rect(inner.x, inner.y + 60, inner.w, inner.h - 90)
            pygame.draw.rect(screen, PANEL2, box, border_radius=18)
            pygame.draw.rect(screen, BORDER, box, width=2, border_radius=18)

            if state == SHOW:
                prog = clamp(show_timer / max(0.001, show_duration), 0.0, 1.0)
                label = "Memorize..."
                color = ACCENT
            elif state == INPUT:
                prog = clamp(input_timer / max(0.001, input_limit), 0.0, 1.0)
                label = "Type before the timer ends!"
                color = (240, 180, 70)
            elif state == FEEDBACK:
                prog = clamp(feedback_timer / max(0.001, feedback_duration), 0.0, 1.0)
                label = "Result..."
                color = (160, 160, 160)
            else:
                prog = 0.0
                label = ""
                color = (160, 160, 160)

            draw_text(screen, label, font_small, MUTED, box.x + 18, box.y + 14)
            bar_bg = pygame.Rect(box.x + 18, box.y + 42, box.w - 36, 12)
            pygame.draw.rect(screen, (45, 50, 65), bar_bg, border_radius=10)
            bar_fg = pygame.Rect(bar_bg.x, bar_bg.y, int(bar_bg.w * (1.0 - prog)), bar_bg.h)
            pygame.draw.rect(screen, color, bar_fg, border_radius=10)

            center = (box.centerx, box.centery + 10)

            if state == SHOW:
                seq_str = format_sequence(sequence)
                draw_center(screen, "Memorize this:", font_mid, MUTED, (center[0], center[1] - 90))
                draw_center(screen, seq_str, font_big, WHITE, (center[0], center[1] - 20))
                draw_center(screen, f"Remaining: {max(0.0, show_duration - show_timer):.1f}s",
                            font_small, MUTED, (center[0], center[1] + 50))

            elif state == INPUT:
                need = len(sequence)
                typed_norm = normalize_typed(typed)

                shown = list(typed_norm) + ["_"] * (need - len(typed_norm))
                shown = shown[:need]
                shown_str = " ".join(shown)

                draw_center(screen, "Now type the same:", font_mid, MUTED, (center[0], center[1] - 110))

                if hint_flash > 0.0:
                    draw_center(screen, "Hint:", font_small, (240, 200, 90), (center[0], center[1] - 70))
                    draw_center(screen, format_sequence(sequence), font_mid, (240, 200, 90), (center[0], center[1] - 40))

                draw_center(screen, shown_str, font_big, WHITE, (center[0], center[1] + 10))

                extra = "Enter=Submit, Backspace=Delete, H=Hint(once), Space=Menu"
                draw_center(screen, f"Time: {max(0.0, input_limit - input_timer):.1f}s   ({extra})",
                            font_small, MUTED, (center[0], center[1] + 90))

                if caret_on and len(typed_norm) < need:
                    slot_w = font_big.size("X")[0] + font_big.size(" ")[0]
                    start_x = center[0] - (slot_w * need) // 2
                    caret_x = start_x + slot_w * len(typed_norm) + slot_w // 2
                    caret_y = center[1] + 42
                    pygame.draw.rect(screen, WHITE, (caret_x - 6, caret_y, 12, 3), border_radius=2)

            elif state == FEEDBACK:
                ok = normalize_typed(typed) == normalize_typed("".join(sequence))
                if ok:
                    draw_center(screen, "✅ Correct!", font_title, GOOD, (center[0], center[1] - 30))
                    draw_center(screen, "Advancing to the next level...", font_mid, MUTED, (center[0], center[1] + 30))
                else:
                    draw_center(screen, "❌ Wrong!", font_title, BAD, (center[0], center[1] - 60))
                    draw_center(screen, f"Correct answer: {format_sequence(sequence)}", font_mid, WHITE, (center[0], center[1] - 10))
                    draw_center(screen, "Retrying (if lives remain)...", font_mid, MUTED, (center[0], center[1] + 40))

            elif state == GAMEOVER:
                draw_center(screen, "GAME OVER", font_title, BAD, (panel.centerx, panel.y + 200))
                draw_center(screen, f"Final Score: {score}", font_big, WHITE, (panel.centerx, panel.y + 265))
                draw_center(screen, "Press R (menu-only) or Ctrl+R (anytime) to Restart. Esc to Quit.",
                            font_mid, MUTED, (panel.centerx, panel.y + 320))

        # Buttons
        btn_bg = (40, 44, 58)
        btn_fg = WHITE
        btn_border = (0, 0, 0)

        btn_start.text = "Start (Space)" if state == MENU else "Menu (Space)"
        btn_mode.text = f"Mode (Ctrl+M): {'Digits' if mode_digits_only else 'Letters+Digits'}"

        btn_start.draw(screen, font_small, btn_bg, btn_fg, btn_border, btn_start.hit(mouse))
        btn_restart.draw(screen, font_small, btn_bg, btn_fg, btn_border, btn_restart.hit(mouse))
        btn_mode.draw(screen, font_small, btn_bg, btn_fg, btn_border, btn_mode.hit(mouse))
        btn_quit.draw(screen, font_small, (58, 40, 40), btn_fg, btn_border, btn_quit.hit(mouse))

        pygame.display.flip()

    pygame.key.stop_text_input()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()