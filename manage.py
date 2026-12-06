#!/usr/bin/env python
import os, sys
if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] in {'migrate', 'runserver', 'collectstatic'}:
        from scripts.install_brand import ensure_fonts
        try:
            ensure_fonts()
        except Exception as exc:
            raise SystemExit(str(exc)) from exc
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)
