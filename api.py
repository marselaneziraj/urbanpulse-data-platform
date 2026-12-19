"""Serve the latest completed analytics snapshot."""
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

app = FastAPI(title='UrbanPulse NYC 311', version='1.0.0')


def read():
    return json.loads(Path('data/report.json').read_text(encoding='utf8'))


@app.get('/')
def dashboard():
    return FileResponse('dashboard.html', media_type='text/html')


@app.get('/health')
def health():
    data = read()
    return {'through': data['dates'][-1], 'quality': data['audit']}


@app.get('/areas')
def areas():
    return list(read()['areas'])


@app.get('/summary')
def summary(area: str = 'Citywide'):
    data = read()
    if area not in data['areas']:
        raise HTTPException(404, 'Select an area from /areas')
    return {'dates': data['dates'], **data['areas'][area]}


@app.get('/predict')
def predict(area: str, problem: str):
    for borough, label, hours, n in read()['model']['estimates']:
        if (borough, label) == (area, problem):
            return {'hours': hours, 'training_examples': n, 'cap_hours': 168}
    raise HTTPException(404, 'Unknown combination or fewer than 30 training records')


@app.get('/estimates')
def estimates():
    return read()['model']
