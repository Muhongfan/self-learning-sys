def state(app):
    return app.state.status()


def submit(app, **payload):
    return app.state.submit(**payload)


def prepare(app, **payload):
    return app.workspace.prepare(**payload)


def save(app, **payload):
    return app.workspace.save(**payload)


def collect(app, **payload):
    return app.workspace.collect(**payload)


def review_info(app, **payload):
    return app.workspace.review_info(**payload)


def review(app, **payload):
    return app.workspace.review(**payload)
