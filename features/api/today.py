def today(app):
    state = app.state.status()
    return {'state': state, 'day': app.loader.day(state['task_id']) if state['task_id'] else None}


def materials(app, name):
    return app.loader.material(app.state.status()['task_id'], name)


def readiness(app, task_id):
    return app.state.readiness(task_id)
