"""Generate editable, self-contained Ptolemy II MoML thermostat models."""
from pathlib import Path
import xml.etree.ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
PARAM = 'ptolemy.data.expr.Parameter'
LOC = 'ptolemy.kernel.util.Location'
STR = 'ptolemy.kernel.util.StringAttribute'
ACTOR = 'ptolemy.actor.TypedCompositeActor'


def prop(parent, name, cls=PARAM, value=None):
    attrs = dict(name=name, **{'class': cls})
    if value is not None:
        attrs['value'] = str(value)
    return E.SubElement(parent, 'property', attrs)


def at(parent, x, y):
    prop(parent, '_location', LOC, f'[{x}, {y}]')


def entity(parent, name, cls, xy=None):
    e = E.SubElement(parent, 'entity', dict(name=name, **{'class': cls}))
    if xy:
        at(e, *xy)
    return e


def port(parent, name, direction, cls='ptolemy.actor.TypedIOPort', xy=None):
    p = E.SubElement(parent, 'port', dict(name=name, **{'class': cls}))
    prop(p, direction, None) if False else E.SubElement(p, 'property', name=direction)
    prop(p, '_showName', 'ptolemy.data.expr.SingletonParameter', 'true')
    if xy:
        at(p, *xy)
    return p


def wire(parent, name, *ports, vertex=None):
    r = E.SubElement(parent, 'relation', dict(name=name, **{'class': 'ptolemy.actor.TypedIORelation'}))
    if vertex:
        E.SubElement(r, 'vertex', name='junction', value=f'[{vertex[0]}, {vertex[1]}]')
    for p in ports:
        E.SubElement(parent, 'link', port=p, relation=name)


def note(parent, name, text, xy, size=13):
    n = prop(parent, name, 'ptolemy.vergil.kernel.attributes.TextAttribute')
    prop(n, 'text', STR, text)
    prop(n, 'textSize', PARAM, size)
    at(n, *xy)


def base(name):
    m = E.Element('entity', dict(name=name, **{'class': ACTOR}))
    prop(m, '_createdBy', 'ptolemy.kernel.attributes.VersionAttribute', '11.0.1')
    prop(m, '_vergilSize', 'ptolemy.actor.gui.SizeAttribute', '[920, 560]')
    prop(m, '_vergilCenter', 'ptolemy.data.expr.ExpertParameter', '{460.0, 280.0}')
    prop(m, '_vergilZoomFactor', 'ptolemy.data.expr.ExpertParameter', '1.0')
    for i, (n, v) in enumerate([
        ('heatOnThreshold', '18.0'), ('heatOffThreshold', '22.0'),
        ('heatingRate', '0.1'), ('coolingRate', '-0.05'),
        ('initialTemp', '15.0'), ('duration', '1000.0'),
        ('stepSize', '1.0'), ('noiseStandardDeviation', '0.0'),
        ('randomSeed', '20261017')]):
        p = prop(m, n, PARAM, v)
        prop(p, '_icon', 'ptolemy.vergil.icon.ValueIcon')
        at(p, 250 + (i // 5) * 300, 35 + (i % 5) * 24)
    return m


def state(parent, name, initial, xy, refinement=None):
    s = entity(parent, name, 'ptolemy.domains.modal.kernel.State', xy)
    prop(s, 'isInitialState', PARAM, str(initial).lower())
    prop(s, '_hideName', 'ptolemy.data.expr.SingletonParameter', 'true')
    if refinement:
        prop(s, 'refinementName', STR, refinement)
        prop(s, '_controllerFactory', 'ptolemy.vergil.modal.modal.HierarchicalStateControllerFactory')


def transition(parent, name, source, target, guard, output=None, angle='0.55', gamma='0.0'):
    r = E.SubElement(parent, 'relation', dict(name=name, **{'class': 'ptolemy.domains.modal.kernel.Transition'}))
    prop(r, 'guardExpression', STR, guard)
    if output:
        prop(r, 'outputActions', 'ptolemy.domains.modal.kernel.OutputActionsAttribute', output)
    prop(r, 'exitAngle', PARAM, angle)
    prop(r, 'gamma', PARAM, gamma)
    prop(r, 'reset', PARAM, 'false')
    for p in [source+'.outgoingPort', target+'.incomingPort']:
        E.SubElement(parent, 'link', port=p, relation=name)


def record_and_plot(m, temperature, heat, continuous=False):
    entity(m, 'Recorder', 'ptolemy.actor.lib.Recorder', (750, 380))
    cls = 'ptolemy.actor.lib.gui.TimedPlotter' if continuous else 'ptolemy.actor.lib.gui.SequencePlotter'
    for n, xy, title, ylabel in [
        ('TemperaturePlot', (750, 215), 'Temperature', 'Temperature (deg C)'),
        ('HeatPlot', (750, 295), 'Heating / cooling rate', 'Rate (deg C / time unit)')]:
        p = entity(m, n, cls, xy)
        if not continuous:
            prop(p, 'xUnit', PARAM, 'stepSize')
        prop(p, '_plotSize', 'ptolemy.actor.gui.SizeAttribute', '[760, 310]')
        conf = E.SubElement(p, 'configure')
        conf.append(E.ProcessingInstruction('plotml', f'<plot><title>{title}</title><xLabel>Time</xLabel><yLabel>{ylabel}</yLabel></plot>'))
    wire(m, 'temperature', temperature, 'Thermostat.temperature', 'TemperaturePlot.input', 'Recorder.input', vertex=(490, 215))
    wire(m, 'heat', heat, 'Thermostat.heat', 'HeatPlot.input', 'Recorder.input', vertex=(565, 295))


def sdf():
    m = base('Thermostat_SDF')
    d = prop(m, 'SDFDirector', 'ptolemy.domains.sdf.kernel.SDFDirector')
    at(d, 80, 45)
    prop(d, 'iterations', PARAM, 'roundToInt(duration / stepSize) + 1')
    prop(d, 'period', PARAM, 'stepSize')
    t = entity(m, 'TemperatureModel', ACTOR, (220, 215))
    prop(t, '_vergilSize', 'ptolemy.actor.gui.SizeAttribute', '[700, 390]')
    port(t, 'heat', 'input', xy=(40, 160))
    port(t, 'temperature', 'output', xy=(620, 160))
    g = entity(t, 'Gaussian', 'ptolemy.actor.lib.Gaussian', (200, 275))
    prop(g, 'standardDeviation', 'ptolemy.actor.parameters.PortParameter', 'noiseStandardDeviation * sqrt(stepSize)')
    prop(g, 'seed', PARAM, 'randomSeed')
    prop(g, 'resetOnEachRun', PARAM, 'true')
    e = entity(t, 'RateToIncrement', 'ptolemy.actor.lib.Scale', (180, 160))
    prop(e, 'factor', PARAM, 'stepSize')
    a = entity(t, 'Accumulator', 'ptolemy.actor.lib.Accumulator', (340, 160))
    prop(a, 'init', PARAM, 'initialTemp')
    delay = entity(t, 'SampleDelay', 'ptolemy.domains.sdf.lib.SampleDelay', (480, 160))
    prop(delay, 'initialOutputs', PARAM, '{initialTemp}')
    wire(t, 'rate', 'heat', 'RateToIncrement.input')
    wire(t, 'increment', 'RateToIncrement.output', 'Accumulator.input')
    wire(t, 'noise', 'Gaussian.output', 'Accumulator.input')
    wire(t, 'sum', 'Accumulator.output', 'SampleDelay.input')
    wire(t, 'temp', 'SampleDelay.output', 'temperature')
    note(t, 'PlantEquation', 'T[k+1] = T[k] + heat[k] * stepSize + noise[k]\nSampleDelay supplies T[0] and breaks the feedback cycle.\nnoise SD = noiseStandardDeviation * sqrt(stepSize)', (55, 25))
    f = entity(m, 'Thermostat', 'ptolemy.domains.modal.kernel.FSMActor', (490, 295))
    prop(f, '_vergilSize', 'ptolemy.actor.gui.SizeAttribute', '[900, 540]')
    prop(f, '_vergilCenter', 'ptolemy.data.expr.ExpertParameter', '{450.0, 270.0}')
    port(f, 'temperature', 'input', xy=(65, 250))
    port(f, 'heat', 'output', xy=(800, 250))
    state(f, 'heating', True, (360, 190))
    state(f, 'cooling', False, (360, 350))
    transition(f, 'turnOff', 'heating', 'cooling', 'temperature >= heatOffThreshold', 'heat = coolingRate', gamma='1.57')
    transition(f, 'turnOn', 'cooling', 'heating', 'temperature <= heatOnThreshold', 'heat = heatingRate', gamma='-1.57')
    transition(f, 'stayHeating', 'heating', 'heating', 'temperature < heatOffThreshold', 'heat = heatingRate', '2.25', '3.14')
    transition(f, 'stayCooling', 'cooling', 'cooling', 'temperature > heatOnThreshold', 'heat = coolingRate', '2.25', '0.0')
    note(f, 'Explanation', 'Initial state: heating. Equality belongs to the switching transition.\nThe four parameters are inherited from the top-level model.\nSelf loops produce heat on every SDF firing.', (70, 20))
    record_and_plot(m, 'TemperatureModel.temperature', 'TemperatureModel.heat')
    note(m, 'Explanation', 'LAB 1  |  Thermostat with hysteresis\nSDF closed loop based on Ptolemy II book, Figures 6.5-6.7.\nDouble click parameters above to edit; open Thermostat to inspect the FSM.\nRecorder stores temperature (channel 0) and heat (channel 1).\nTime unit is a modeling convention; the reference does not specify seconds.', (85, 420))
    return m


def continuous():
    m = base('Thermostat_Continuous')
    d = prop(m, 'ContinuousDirector', 'ptolemy.domains.continuous.kernel.ContinuousDirector')
    at(d, 80, 45)
    for n, v in [('stopTime','duration'), ('maxStepSize','stepSize'), ('initStepSize','0.01'), ('errorTolerance','1.0e-8')]:
        prop(d, n, PARAM, v)
    it = entity(m, 'Integrator', 'ptolemy.domains.continuous.lib.Integrator', (250, 215))
    prop(it, 'initialState', PARAM, 'initialTemp')
    f = entity(m, 'Thermostat', 'ptolemy.domains.modal.modal.ModalModel', (490, 295))
    prop(f, 'directorClass', STR, 'ptolemy.domains.continuous.kernel.HybridModalDirector')
    port(f, 'temperature', 'input', 'ptolemy.domains.modal.modal.ModalPort')
    port(f, 'heat', 'output', 'ptolemy.domains.modal.modal.ModalPort')
    c = entity(f, '_Controller', 'ptolemy.domains.modal.modal.ModalController')
    prop(c, '_vergilSize', 'ptolemy.actor.gui.SizeAttribute', '[850, 480]')
    port(c, 'temperature', 'input', 'ptolemy.domains.modal.modal.RefinementPort', (55, 230))
    cp = port(c, 'heat', 'output', 'ptolemy.domains.modal.modal.RefinementPort', (780, 230))
    E.SubElement(cp, 'property', name='input')
    state(c, 'heating', True, (280, 230), 'HeatingFlow')
    state(c, 'cooling', False, (570, 230), 'CoolingFlow')
    transition(c, 'turnOff', 'heating', 'cooling', 'temperature >= heatOffThreshold', gamma='0.0')
    transition(c, 'turnOn', 'cooling', 'heating', 'temperature <= heatOnThreshold', gamma='3.14')
    note(c, 'Explanation', 'Continuous modes: dT/dt = heatingRate or coolingRate.\nHybridModalDirector locates guard crossings.\nThe external Integrator is never reset at a mode switch.', (90, 40))
    for n, value in [('HeatingFlow','heatingRate'), ('CoolingFlow','coolingRate')]:
        r = entity(f, n, 'ptolemy.domains.modal.modal.Refinement')
        rd = prop(r, 'ContinuousDirector', 'ptolemy.domains.continuous.kernel.ContinuousDirector')
        at(rd, 80, 45)
        port(r, 'temperature', 'input', 'ptolemy.domains.modal.modal.RefinementPort', (40, 150))
        port(r, 'heat', 'output', 'ptolemy.domains.modal.modal.RefinementPort', (380, 150))
        k = entity(r, 'Rate', 'ptolemy.actor.lib.Const', (210, 150))
        prop(k, 'value', PARAM, value)
        wire(r, 'rate', 'Rate.output', 'heat')
    wire(f, 'temp', 'temperature', '_Controller.temperature', 'HeatingFlow.temperature', 'CoolingFlow.temperature')
    wire(f, 'rate', 'heat', '_Controller.heat', 'HeatingFlow.heat', 'CoolingFlow.heat')
    record_and_plot(m, 'Integrator.state', 'Integrator.derivative', continuous=True)
    note(m, 'Explanation', 'LAB 1  |  Continuous hybrid thermostat\nContinuousDirector + Integrator + two-mode ModalModel.\nstepSize controls maximum integration step; noise is unused in this model.\nRecorder preserves superdense events (equal physical times can repeat).', (85, 420))
    return m


if __name__ == '__main__':
    for name, model in [('Thermostat_SDF', sdf()), ('Thermostat_Continuous', continuous())]:
        E.indent(model, space='    ')
        header = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE entity PUBLIC "-//UC Berkeley//DTD MoML 1//EN" "http://ptolemy.eecs.berkeley.edu/xml/dtd/MoML_1.dtd">\n'
        (ROOT/'models'/f'{name}.xml').write_text(header+E.tostring(model, encoding='unicode')+'\n')
        print('Created', name)
