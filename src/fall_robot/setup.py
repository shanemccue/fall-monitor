from setuptools import setup


setup(
    name='fall_robot',
    version='1.0.0',
    packages=['fall_robot'],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/fall_robot']),
        ('share/fall_robot', ['package.xml']),
        ('share/fall_robot/launch', ['launch/simulation.launch.py']),
        ('share/fall_robot/worlds', ['worlds/room.sdf']),
    ],
    install_requires=['setuptools'],
    entry_points={
        'console_scripts': [
            'person_node = fall_robot.person_node:main',
            'fall_node = fall_robot.fall_node:main',
            'perception_node = fall_robot.perception_node:main',
            'control_node = fall_robot.control_node:main',
        ],
    },
)
