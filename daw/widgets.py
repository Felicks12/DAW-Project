"""Small reusable UI helpers: icon buttons, tooltips, brass bevels, rivets,
riveted panels."""

import math

import pygame

from .theme import *

BTN_DISABLED = (36, 33, 31)
BTN_DISABLED_TEXT = (96, 90, 82)

# Buttons whose label is one of these draw an icon instead of the text.
# label -> (icon, tooltip)
ICON_BUTTONS = {
    "Play": ("play", "Play  (Space)"),
    "Pause": ("pause", "Pause  (Space)"),
    "Stop": ("stop", "Stop"),
    "View All": ("eye", "View all tracks"),
    "Effects": ("fx", "Effects panel"),
}
EFFECTS_BUTTON_W = 42       # the side panel creates this button wider than needed
TOOLTIP_DELAY_MS = 450

_pending_tooltip = {}


# ---------------------------------------------------------------------------
# Metal plate drawing
# ---------------------------------------------------------------------------

def draw_bevel(screen, rect, color, radius=4, border=BRASS_DARK):
    """Raised metal-plate look: lit top edge, shaded bottom edge, brass rim."""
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


def draw_panel_frame(screen, rect, fill, radius=4, border=BRASS):
    """Plate with a brass rim (no rivets; add them AFTER the content)."""
    pygame.draw.rect(screen, fill, rect, border_radius=radius)
    pygame.draw.rect(screen, border, rect, 1, border_radius=radius)


def draw_panel_rivets(screen, rect, inset=6):
    """One rivet in each corner."""
    for x in (rect.x + inset, rect.right - inset - 1):
        for y in (rect.y + inset, rect.bottom - inset - 1):
            draw_rivet(screen, x, y)


def draw_riveted_panel(screen, rect, fill, border=BRASS, radius=6):
    """Dark plate with a thick brass rim and rivets in the corners."""
    pygame.draw.rect(screen, fill, rect, border_radius=radius)
    pygame.draw.rect(screen, border, rect, 2, border_radius=radius)
    draw_panel_rivets(screen, rect, inset=8)


# ---------------------------------------------------------------------------
# Icons
# ---------------------------------------------------------------------------

def draw_icon(screen, font, name, rect, color):
    cx, cy = rect.center

    if name == "play":
        pygame.draw.polygon(screen, color, [(cx - 3, cy - 7), (cx - 3, cy + 7), (cx + 8, cy)])

    elif name == "pause":
        pygame.draw.rect(screen, color, (cx - 6, cy - 7, 4, 14), border_radius=1)
        pygame.draw.rect(screen, color, (cx + 2, cy - 7, 4, 14), border_radius=1)

    elif name == "stop":
        pygame.draw.rect(screen, color, (cx - 6, cy - 6, 12, 12), border_radius=2)

    elif name == "eye":
        outline = [
            (cx - 10, cy), (cx - 6, cy - 4), (cx - 2, cy - 6), (cx + 2, cy - 6), (cx + 6, cy - 4),
            (cx + 10, cy), (cx + 6, cy + 4), (cx + 2, cy + 6), (cx - 2, cy + 6), (cx - 6, cy + 4),
        ]
        pygame.draw.polygon(screen, color, outline, 2)
        pygame.draw.circle(screen, color, (cx, cy), 4)
        pygame.draw.circle(screen, darken(color, 0.85), (cx, cy), 1)

    elif name == "fx":
        text = font.render("FX", True, color)
        screen.blit(text, (cx - 16, cy - text.get_height() // 2))

        star_x, star_y = cx + 12, cy - 1
        points = []

        for i in range(10):
            angle = -math.pi / 2 + i * math.pi / 5
            radius = 6.0 if i % 2 == 0 else 2.6
            points.append((star_x + radius * math.cos(angle), star_y + radius * math.sin(angle)))

        pygame.draw.polygon(screen, BRASS_LIGHT, points)


def draw_pending_tooltip(screen, font):
    """Draw (and clear) the tooltip a hovered button asked for."""
    if not _pending_tooltip:
        return

    rect, tip = _pending_tooltip["tip"]
    _pending_tooltip.clear()

    text = font.render(tip, True, TEXT_COLOR)
    box = pygame.Rect(rect.x, rect.bottom + 6, text.get_width() + 14, text.get_height() + 8)
    box.right = min(box.right, screen.get_width() - 4)

    draw_panel_frame(screen, box, DROPDOWN_BG, radius=3)
    screen.blit(text, (box.x + 7, box.y + 4))


# ---------------------------------------------------------------------------
# Widgets
# ---------------------------------------------------------------------------

class Button:
    def __init__(self, rect, label, dropdown=False, tooltip=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.dropdown = dropdown
        self.tooltip = tooltip
        self.pressed_until = 0
        self._hover_since = None
        # A disabled button is greyed out and ignores clicks.
        self.disabled = False

        if label == "Effects":
            self.rect.width = EFFECTS_BUTTON_W

    def contains(self, pos):
        return not self.disabled and self.rect.collidepoint(pos)

    def flash(self, duration=65):
        self.pressed_until = pygame.time.get_ticks() + duration

    def draw(self, screen, font, active=False, active_color=BTN_ACTIVE):
        now = pygame.time.get_ticks()
        color = active_color if active else BTN_COLOR
        if now < self.pressed_until:
            color = FLASH_COLOR
        if self.disabled:
            color = BTN_DISABLED

        draw_bevel(screen, self.rect, color, radius=3)

        icon, icon_tip = ICON_BUTTONS.get(self.label, (None, None))

        if self.disabled:
            text_color = BTN_DISABLED_TEXT
        elif now < self.pressed_until:
            text_color = (30, 20, 14)
        else:
            text_color = TEXT_COLOR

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

        if icon:
            draw_icon(screen, font, icon, self.rect, text_color)
        else:
            text = font.render(self.label, True, text_color)
            tx = self.rect.x + (text_area_right - self.rect.x - text.get_width()) // 2
            ty = self.rect.y + (self.rect.height - text.get_height()) // 2
            screen.blit(text, (tx, ty))

        # Tooltip after the mouse rests on the button for a moment.
        tip = self.tooltip or icon_tip

        if tip and not self.disabled and self.rect.collidepoint(pygame.mouse.get_pos()):
            if self._hover_since is None:
                self._hover_since = now
            elif now - self._hover_since > TOOLTIP_DELAY_MS:
                _pending_tooltip["tip"] = (self.rect, tip)
        else:
            self._hover_since = None


def draw_arrow(screen, font, x, y, direction="right"):
    """Draw a small text arrow; this is deliberately subtle."""
    symbol = ">" if direction == "right" else "v"
    screen.blit(font.render(symbol, True, BRASS_LIGHT), (x, y))
