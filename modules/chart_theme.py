"""
Shared Royal Lavender & Indigo Plotly styling.
"""

COLORS = [
    "#7C3AED",
    "#4F46E5",
    "#A78BFA",
    "#6366F1",
    "#5B21B6",
    "#A5B4FC",
    "#C4B5FD",
]

CORRELATION_SCALE = [
    "#B91C1C",
    "#F5F3FF",
    "#5B21B6",
]

SEQUENTIAL_SCALE = [
    "#C4B5FD",
    "#5B21B6",
]


def style_chart(fig):

    fig.update_layout(
        template="plotly_white",

        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",

        font=dict(
            family="Outfit, Segoe UI, sans-serif",
            color="#312E81",
            size=12,
        ),

        colorway=COLORS,

        margin=dict(
            l=20,
            r=20,
            t=60,
            b=30,
        ),

        height=400,

        legend=dict(
            bgcolor="rgba(0,0,0,0)",
        ),
    )

    fig.update_xaxes(
        gridcolor="#DDD6FE",
        zerolinecolor="#A5B4FC",
        automargin=True,
    )

    fig.update_yaxes(
        gridcolor="#DDD6FE",
        zerolinecolor="#A5B4FC",
        automargin=True,
    )

    return fig