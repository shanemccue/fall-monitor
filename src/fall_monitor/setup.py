from setuptools import find_packages, setup

package_name = 'fall_monitor'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='shane-mccue',
    maintainer_email='shane-mccue@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
		'image_source_node = fall_monitor.image_source_node:main',
		'pose_node = fall_monitor.pose_node:main',
		'fall_detector_node = fall_monitor.fall_detector_node:main',
        ],
    },
)
