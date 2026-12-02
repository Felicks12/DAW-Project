"""Small reusable UI helpers (brass-bevel buttons, rivets, riveted panels).

Palette colors are looked up when drawing (never used as default argument
values) so that switching between the dark and light theme works.
"""

import pygame

from .theme import *


def draw_bevel(screen, rect, color, radius=4, border=None):
    """Raised metal-plate look: lit top edge, shaded bottom edge, brass rim."""
    if border is None:
        border = BRASS_DARK

    pygame.draw.rect(screen, color, rect, border_radius=radius)

    if rect.width > 2 * radius + 2 and rect.height > 6:
        pygame.draw.line(
            screen, lighten(color, 0.22),
            (rect.x + radius, rect.y + 1), (rect.right - radius - 1, rect.y + 1))
        pygame.draw.line(
            screen, darken(color, 0.35),
            (rect.x + radius, rect.bottom - 2), (rect.right - radius - 1, rect.bottom - 2))

    pygame.draw.rect(screen, border, rect, 1, border_radius=radius)


def draw_rivet(screen, x, y, radius=2):
    pygame.draw.circle(screen, darken(BRASS, 0.55), (x + 1, y + 1), radius)
    pygame.draw.circle(screen, BRASS_LIGHT, (x, y), radius)


def draw_riveted_panel(screen, rect, fill, border=None, radius=6):
    """Plate with a brass rim and a rivet in each corner."""
    if border is None:
        border = BRASS

    pygame.draw.rect(screen, fill, rect, border_radius=radius)
    pygame.draw.rect(screen, border, rect, 2, border_radius=radius)

    inset = 8
    for x in (rect.x + inset, rect.right - inset):
        for y in (rect.y + inset, rect.bottom - inset):
            draw_rivet(screen, x, y)


class Button:
    def __init__(self, rect, label, dropdown=False):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.dropdown = dropdown
        self.pressed_until = 0
        # A disabled button is greyed out and ignores clicks.
        self.disabled = False

    def contains(self, pos):
        return not self.disabled and self.rect.collidepoint(pos)

    def flash(self, duration=65):
        self.pressed_until = pygame.time.get_ticks() + duration

    def draw(self, screen, font, active=False, active_color=None):
        if active_color is None:
            active_color = BTN_ACTIVE

        now = pygame.time.get_ticks()
        color = active_color if active else BTN_COLOR
        if now < self.pressed_until:
            color = FLASH_COLOR
        if self.disabled:
            color = BTN_DISABLED

        draw_bevel(screen, self.rect, color)

        if self.dropdown:
            section_w = 18
            section = pygame.Rect(self.rect.right - section_w, self.rect.y + 2, section_w - 2, self.rect.height - 4)
            pygame.draw.rect(screen, DROPDOWN_ARROW_BG, section)
            pygame.draw.line(screen, BRASS_DARK, (section.left, section.top), (section.left, section.bottom))
            points = [(section.centerx - 3, section.centery - 2), (section.centerx + 3, section.centery - 2), (section.centerx, section.centery + 3)]
            pygame.draw.polygon(screen, BTN_DISABLED_TEXT if self.disabled else BRASS_LIGHT, points)
            text_area_right = section.left - 3
        else:
            text_area_right = self.rect.right

        if self.disabled:
            text_color = BTN_DISABLED_TEXT
        elif now < self.pressed_until:
            text_color = (34, 22, 14)
        else:
            text_color = TEXT_COLOR

        text = font.render(self.label, True, text_color)
        tx = self.rect.x + (text_area_right - self.rect.x - text.get_width()) // 2
        ty = self.rect.y + (self.rect.height - text.get_height()) // 2
        screen.blit(text, (tx, ty))


def draw_arrow(screen, font, x, y, direction="right"):
    """Draw a small text arrow; this is deliberately subtle."""
    symbol = ">" if direction == "right" else "v"
    screen.blit(font.render(symbol, True, BRASS_LIGHT), (x, y))
