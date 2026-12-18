# Patient Fall Detection Robot

Joshua Nazareth, 5956881, nazar110@umn.edu

Shane McCue, 5871097, mccue057@umn.edu

Raven Gao

The robot uses OpenCV to detect a fall in Gazebo and stops about 1 m from the person.

Run in both terminals inside csci4551_ws:

source /opt/ros/jazzy/setup.bash

export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp (this line was only needed when running in wsl o0n my laptop should not be needed for native Linux.)


## Terminal 1 - Start Simulation

colcon build

source install/setup.bash

ros2 launch fall_robot simulation.launch.py


## Terminal 2 - Trigger Fall

source install/setup.bash

ros2 run fall_robot fall_node
