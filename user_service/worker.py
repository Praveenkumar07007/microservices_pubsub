#!/usr/bin/env python
"""
Celery worker startup script
"""
import os
import sys

# Add the current directory to sys.path so that the app module can be imported
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    from app.tasks.celery_app import app
    app.worker_main(["worker", "--pool=solo", "--loglevel=info"])
