"""Calculate when two acoustic beams cross."""

# /// script
# dependencies = [
#   "shapely",
#   "matplotlib",
#   "streamlit",
# ]
# ///
import streamlit as st
from shapely import Point, LineString, Polygon
from shapely import crosses, intersection, affinity, plotting
import matplotlib.pyplot as plt
import math

###################################################################################
# Kongsberg transducer shape database

# Diameter is of transduer body [m]
# Thickness of of transducer body (height) [m]
# bw is acoustic 2-way beamwidth [deg]
transducers = {
    'ES38-18DK-single': {'diameter': 0.190, 'thickness': 0.131, 'bw': 18, 'freq': 38},
    'ES70-18CD': {'diameter': 0.180, 'thickness': 0.0852, 'bw': 18, 'freq': 70},
    'ES120-18CDK': {'diameter': 0.066, 'thickness': 0.055, 'bw': 18, 'freq': 120},
    'ES200-7CDK-split': {'diameter': 0.090, 'thickness': 0.045, 'bw': 7, 'freq': 200},
    }



horizontal_spacing = st.sidebar.number_input('Horizontal spacing (mm)', min_value=0.0,
                                             max_value=600.0, value=370.0, step=1.0) * 1e-3
vertical_spacing = st.sidebar.number_input('Vertical spacing (mm)', min_value=-500.0,
                                             max_value=500.0, value=0.0, step=1.0) * 1e-3

t1_name = st.sidebar.selectbox('T1 type', options=transducers.keys(), index=0)
t2_name = st.sidebar.selectbox('T2 type', options=transducers.keys(), index=2)

t1_spacer = st.sidebar.slider('T1 spacer (mm)', min_value=0.0, max_value=15.0, value=0.0, step=0.1)
t2_spacer = st.sidebar.slider('T2 spacer (mm)', min_value=0.0, max_value=15.0, value=0.0, step=0.1)


###################################################################################
# Transducer pair setup

# T1 is to the left, T2 to the right

# Transducer spacing (centre to centre)
# horizontal_spacing = 0.370  # [m] transducer 2 is always to the right of transducer 1
# vertical_spacing = 0.0  # [m] +ve means transducer 2 is higher than transducer 1

system = []
# spacer units are m, negative values make T2 point towards T1
# system.append([{'name': 'ES38-18DK-single', 'spacer': 0.008, 'freq': 38},
#                {'name': 'ES120-18CDK', 'spacer': -0.0043, 'freq': 120}])
system.append([{'name': t1_name, 'spacer': t1_spacer*1e-3, 'freq': transducers[t1_name]['freq']},
               {'name': t2_name, 'spacer': -t2_spacer*1e-3, 'freq': transducers[t1_name]['freq']}])

# system.append([{'name': 'ES70-18CD', 'spacer': 0.006, 'freq': 70},
#                {'name': 'ES200-7CDK-split', 'spacer': -0.0066, 'freq': 200}])

for t1, t2 in system:

    # These are angle [deg] rotated away from horizontal (+ve for anticlockwise)
    t1_angle = math.degrees(math.atan(t1['spacer'] / transducers[t1['name']]['diameter']))
    t2_angle = math.degrees(math.atan(t2['spacer'] / transducers[t2['name']]['diameter']))

    t1_beamwidth = transducers[t1['name']]['bw']
    t2_beamwidth = transducers[t2['name']]['bw']

    ###################################################################################
    # Set the origin to be at the centre of transducer 1's face
    t1_0 = Point([0.0, 0.0])
    t2_0 = Point([horizontal_spacing, vertical_spacing])

    # work with lines of this length in the geometry
    line_length = 30 # [m]

    # Make a line for the on-axis of each transducer
    t1_onaxis = affinity.rotate(LineString([t1_0, Point([t1_0.x, -line_length])]), t1_angle, origin=t1_0)
    t2_onaxis = affinity.rotate(LineString([t2_0, Point([t2_0.x, -line_length])]), t2_angle, origin=t2_0)

    # And lines for the extents of the 3 dB beamwidths
    t1_outerL = affinity.rotate(t1_onaxis, -t1_beamwidth/2, origin=t1_0)
    t1_outerR = affinity.rotate(t1_onaxis, t1_beamwidth/2, origin=t1_0)

    t2_outerL = affinity.rotate(t2_onaxis, -t2_beamwidth/2, origin=t2_0)
    t2_outerR = affinity.rotate(t2_onaxis, t2_beamwidth/2, origin=t2_0)

    # make polygons that show the beam as a polygon
    t1_beam = Polygon([t1_0, t1_outerL.coords[-1], t1_outerR.coords[-1]])
    t2_beam = Polygon([t2_0, t2_outerL.coords[-1], t2_outerR.coords[-1]])

    # Where do those lines cross?
    if not crosses(t1_onaxis, t2_onaxis):
        print('On axis lines do not cross!')
        cross_at = None
        cross_depth = None
    else:
        cross_at = intersection(t1_onaxis, t2_onaxis)
        cross_depth = abs(cross_at.y)


    fig, ax = plt.subplots(1,1)

    # The onaxis lines
    plotting.plot_line(t1_onaxis, ax=ax, linewidth=1, add_points=False, linestyle='--')
    plotting.plot_line(t2_onaxis, ax=ax, linewidth=1, add_points=False, linestyle='--')

    # The beam outer boundaries
    plotting.plot_polygon(t1_beam, add_points=False, color='green')
    plotting.plot_polygon(t2_beam, add_points=False, color='blue')

    # The transducer locations
    plotting.plot_points([t1_0, t2_0], color='orange', marker='s')

    # The onaxis intersection location
    if cross_at:
        plotting.plot_points(cross_at, color='red')

    # Some labels
    ax.annotate('T1', list(t1_0.coords)[0], horizontalalignment='right')
    ax.annotate('T2', list(t2_0.coords)[0], horizontalalignment='left')

    label = (f'T1: {t1["name"]}\n'
             f'T2: {t2["name"]}\n\n'
             f'T1 spacer: {t1["spacer"]*1e3:.1f} mm\n'
             f'T2 spacer: {t2["spacer"]*-1e3:.1f} mm\n\n'
             f'T1 bw: {t1_beamwidth:.0f}°\n'
             f'T2 bw: {t2_beamwidth:.0f}°\n\n'
             f'T1 angle: {t1_angle:.1f}°\n'
             f'T2 angle: {t2_angle:.1f}°\n\n'
             f'Vert. spacing: {vertical_spacing*1000:.1f} mm\n'
             f'Horiz. spacing: {horizontal_spacing*1000:.1f} mm\n\n')

    if cross_depth:
        label += f'Beam centres cross at {cross_depth:.1f} m'
    else:
        label += 'Beam centres do not cross'

    ax.text(1.1, .5, label, transform=ax.transAxes, verticalalignment='center')

    ax.set_aspect('equal')
    ax.set_xlabel('x [m]')
    ax.set_ylabel('y [m]')
    ax.set_title('')

    st.pyplot(fig)

    # savefile = f'Beam overlap for {t1["freq"]} {t2["freq"]} kHz system.png'
    # fig.savefig(savefile, bbox_inches='tight', dpi=300)
