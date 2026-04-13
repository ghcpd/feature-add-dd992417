"""Synthetic tests verifying the join filter works correctly in various modes.

The ``|join`` filter must correctly receive and use the evaluation context
to handle escaping, attribute access, and HTML safety.
"""

import asyncio

import pytest
from markupsafe import Markup

from jinja2 import Environment


class TestJoinFilterSync:
    """Verify join filter works correctly in synchronous mode."""

    def test_join_basic(self):
        env = Environment()
        tmpl = env.from_string('{{ items|join("|") }}')
        result = tmpl.render(items=[1, 2, 3])
        assert result == "1|2|3"

    def test_join_default_separator(self):
        env = Environment()
        tmpl = env.from_string("{{ items|join }}")
        result = tmpl.render(items=["a", "b", "c"])
        assert result == "abc"

    def test_join_with_attribute(self):
        env = Environment()
        tmpl = env.from_string("{{ users|join(', ', attribute='name') }}")
        users = [{"name": "Alice"}, {"name": "Bob"}]
        result = tmpl.render(users=users)
        assert result == "Alice, Bob"

    def test_join_autoescape(self):
        env = Environment(autoescape=True)
        tmpl = env.from_string("{{ items|join }}")
        result = tmpl.render(items=["<b>bold</b>", Markup("<i>italic</i>")])
        assert "&lt;b&gt;" in result
        assert "<i>italic</i>" in result

    def test_join_in_chain(self):
        """Join used after another filter — common in templates."""
        env = Environment()
        tmpl = env.from_string('{{ items|select("odd")|join("|") }}')
        result = tmpl.render(items=[1, 2, 3, 4, 5])
        assert result == "1|3|5"


class TestJoinFilterAsync:
    """Verify join filter works in async mode."""

    def test_join_async_sync_render(self):
        """Even in an async environment, sync render must work for join."""
        env = Environment(enable_async=True)
        tmpl = env.from_string('{{ items|join("|") }}')
        result = tmpl.render(items=[1, 2, 3])
        assert result == "1|2|3"

    def test_join_async_render(self):
        env = Environment(enable_async=True)
        tmpl = env.from_string('{{ items|join("|") }}')

        async def do_render():
            return await tmpl.render_async(items=[1, 2, 3])

        result = asyncio.run(do_render())
        assert result == "1|2|3"

    def test_join_async_with_attribute(self):
        env = Environment(enable_async=True)
        tmpl = env.from_string("{{ users|join(', ', attribute='name') }}")
        users = [{"name": "Alice"}, {"name": "Bob"}]

        async def do_render():
            return await tmpl.render_async(users=users)

        result = asyncio.run(do_render())
        assert result == "Alice, Bob"

    def test_join_async_autoescape(self):
        env = Environment(autoescape=True, enable_async=True)
        tmpl = env.from_string("{{ items|join }}")

        async def do_render():
            return await tmpl.render_async(
                items=["<b>bold</b>", Markup("<i>italic</i>")]
            )

        result = asyncio.run(do_render())
        assert "&lt;b&gt;" in result
        assert "<i>italic</i>" in result

    def test_join_chained_async(self):
        """Join after select in async env — exercises async dispatch."""
        env = Environment(enable_async=True)
        tmpl = env.from_string('{{ items|select("odd")|join("|") }}')
        result = tmpl.render(items=[1, 2, 3, 4, 5])
        assert result == "1|3|5"


class TestJoinFilterEvalContext:
    """Verify that the join filter correctly handles evaluation context
    for escaping decisions."""

    def test_join_html_delimiter(self):
        """When the delimiter has __html__, join should use Markup join."""
        env = Environment(autoescape=True)
        tmpl = env.from_string("{{ items|join(sep) }}")
        result = tmpl.render(items=["a", "b"], sep=Markup(" &amp; "))
        assert result == "a &amp; b"

    def test_join_no_autoescape(self):
        """Without autoescape, join does simple string concatenation."""
        env = Environment()
        tmpl = env.from_string('{{ items|join(" - ") }}')
        result = tmpl.render(items=["<a>", "<b>"])
        assert result == "<a> - <b>"

    def test_join_empty_list(self):
        env = Environment()
        tmpl = env.from_string('{{ items|join("|") }}')
        result = tmpl.render(items=[])
        assert result == ""

    def test_join_single_item(self):
        env = Environment()
        tmpl = env.from_string('{{ items|join("|") }}')
        result = tmpl.render(items=["only"])
        assert result == "only"
