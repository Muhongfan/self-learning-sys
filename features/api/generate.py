def generate(app, topic):
    return app.generator.preview(topic)


def save(app, id, confirmed):
    return app.generator.save(id, confirmed)
