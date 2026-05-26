class SynchronizationRenderer:
    """
    Standardizes layout styles, visual indicators, cell formatting,
    and visual consistency across PDF and text-based export representations.
    """
    def format_subject_cell(self, name: str, room: str) -> str:
        """
        Formats a standard subject block entry.
        """
        room_suffix = f" ({room})" if room else ""
        return f"{name}{room_suffix}"

    def get_layout_styles(self) -> dict:
        """
        Returns modern style parameters for premium PDF rendering.
        """
        return {
            "font_family": "Helvetica",
            "colors": {
                "primary": "#1a365d",   # Sleek deep navy
                "secondary": "#2b6cb0", # Vibrant slate blue
                "accent": "#dd6b20",    # Muted safety orange for cohorts
                "background": "#f7fafc",# Off-white clean background
                "text": "#2d3748"       # Dark charcoal
            },
            "borders": {
                "grid_width": 0.5,
                "grid_color": "#cbd5e0"
            }
        }
