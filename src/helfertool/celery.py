from __future__ import absolute_import, unicode_literals

import logging.config
import os

from django.conf import settings
from django.core.mail import mail_admins
from django.views.debug import ExceptionReporter

from celery import Celery
from celery.signals import setup_logging, task_failure
from celery.schedules import crontab

# set the default Django settings module for the 'celery' program.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "helfertool.settings")

# init celery
app = Celery("helfertool")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


# if this signal is connected, celery does not replace our logging config with its own
@setup_logging.connect
def configure_logging(**kwargs):
    logging.config.dictConfig(settings.LOGGING)


@app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    # note: exceptions in this code are not displayed in celery
    # for debugging, add own exception handling that prints all exceptions
    #
    # additionally, django is not fully loaded here. importing models will fail
    try:
        from mail.tasks import receive_mails

        sender.add_periodic_task(settings.RECEIVE_INTERVAL, receive_mails.s())

        from news.tasks import cleanup

        sender.add_periodic_task(3600, cleanup.s())

        from adminautomation.tasks import event_archive_automation

        sender.add_periodic_task(crontab(hour=21, minute=0), event_archive_automation.s())
    except Exception as e:
        print(f"ERROR during setup of periodic tasks (setup_periodic_tasks): {e}")


@task_failure.connect
def celery_error_handler(task_id, exception, traceback, einfo, *args, **kwargs):
    if settings.DEBUG:
        return

    mail_subject = "Task exception - {}".format(exception)
    mail_subject = mail_subject.replace("\n", " ")[:250]

    reporter = ExceptionReporter(None, einfo.type, exception, traceback)
    mail_text = reporter.get_traceback_text()

    mail_admins(mail_subject, mail_text)
