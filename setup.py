from setuptools import find_packages, setup

package_name = "spray_mission_monitor"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Developer",
    maintainer_email="developer@example.com",
    description="ROS 2 bag conversion, live telemetry visualization, and tank-empty detection.",
    license="MIT",
    entry_points={
        "console_scripts": [
            "csv_to_bag = spray_mission_monitor.csv_to_bag:main",
            "mission_visualizer = spray_mission_monitor.mission_visualizer:main",
            "evaluate_detector = spray_mission_monitor.evaluate_detector:main",
        ],
    },
)
