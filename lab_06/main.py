import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import root

# =====================================================================
# 1. ИСХОДНЫЕ ДАННЫЕ И ПОСТАНОВКА ЗАДАЧИ
# =====================================================================

# Длины звеньев 3-звенного плоского манипулятора, м
L1 = 0.4
L2 = 0.3
L3 = 0.2

# Целевая поза схвата
X_target = 0.5
Y_target = 0.3
phi_target = np.deg2rad(45.0)  # 45 град ≈ 0.7854 рад

# Начальное приближение углов сочленений, рад
theta0 = np.array([0.1, 0.1, 0.1])


def forward_kinematics(theta):
    """
    Прямая кинематика 3-звенного плоского манипулятора.
    Возвращает координаты всех узлов (основание, шарниры 2 и 3, схват)
    и итоговую ориентацию схвата phi.
    """
    t1, t2, t3 = theta
    a1 = t1
    a2 = t1 + t2
    a3 = t1 + t2 + t3

    x0, y0 = 0.0, 0.0
    x1 = L1 * np.cos(a1)
    y1 = L1 * np.sin(a1)

    x2 = x1 + L2 * np.cos(a2)
    y2 = y1 + L2 * np.sin(a2)

    x3 = x2 + L3 * np.cos(a3)
    y3 = y2 + L3 * np.sin(a3)

    points_x = np.array([x0, x1, x2, x3])
    points_y = np.array([y0, y1, y2, y3])
    return points_x, points_y, a3


def inverse_kinematics_residuals(theta):
    """
    Система нелинейных уравнений обратной кинематики F(theta) = 0.
    """
    px, py, phi = forward_kinematics(theta)
    f1 = px[-1] - X_target
    f2 = py[-1] - Y_target
    f3 = phi - phi_target
    return np.array([f1, f2, f3])


# =====================================================================
# 2. РЕШЕНИЕ ОБРАТНОЙ ЗАДАЧИ КИНЕМАТИКИ (scipy.optimize.root)
# =====================================================================

sol = root(inverse_kinematics_residuals, theta0, method="hybr")

if not sol.success:
    raise RuntimeError(f"Решение не сошлось: {sol.message}")

theta_sol = sol.x
theta_norm = (theta_sol + np.pi) % (2 * np.pi) - np.pi

print("--- Результаты решения обратной задачи кинематики ---")
print(f"Статус сходимости: {sol.message}")
print(f"Количество вычислений функции: {sol.nfev}")
for i, angle in enumerate(theta_sol, start=1):
    print(f"theta_{i} = {angle: .6f} рад ({np.rad2deg(angle): .3f} град)")

print("\nПриведённые углы в диапазоне [-pi, pi]:")
for i, angle in enumerate(theta_norm, start=1):
    print(f"theta_{i} = {angle: .6f} рад ({np.rad2deg(angle): .3f} град)")


# =====================================================================
# 3. ПРОВЕРКА ПРАВИЛЬНОСТИ РЕШЕНИЯ (ПРЯМАЯ КИНЕМАТИКА И НОРМА НЕВЯЗКИ)
# =====================================================================

px, py, phi_actual = forward_kinematics(theta_sol)
residuals = inverse_kinematics_residuals(theta_sol)
residual_norm = np.linalg.norm(residuals)

print("\n--- Проверка подстановкой в прямую кинематику ---")
print(f"Полученная поза схвата: X = {px[-1]:.6f} м (цель {X_target:.4f} м)")
print(f"                        Y = {py[-1]:.6f} м (цель {Y_target:.4f} м)")
print(
    f"                      phi = {phi_actual:.6f} рад "
    f"({np.rad2deg(phi_actual):.3f} град, цель {np.rad2deg(phi_target):.1f} град)"
)
print(f"Вектор невязки F(theta): [{residuals[0]:.3e}, {residuals[1]:.3e}, {residuals[2]:.3e}]")
print(f"Норма невязки ||F(theta)||_2 = {residual_norm:.3e}")


# =====================================================================
# 4. ВИЗУАЛИЗАЦИЯ КИНЕМАТИЧЕСКОЙ СХЕМЫ МАНИПУЛЯТОРА
# =====================================================================

def plot_manipulator(points_x, points_y, phi_end, show=True):
    """Строит кинематическую схему 3-звенного плоского манипулятора в координатах X-Y."""
    fig, ax = plt.subplots(figsize=(8, 6))

    # Звенья (отрезки линий)
    link_colors = ["#1f77b4", "#2ca02c", "#ff7f0e"]
    link_lengths = [L1, L2, L3]
    for i in range(3):
        ax.plot(
            [points_x[i], points_x[i + 1]],
            [points_y[i], points_y[i + 1]],
            color=link_colors[i],
            linewidth=4,
            solid_capstyle="round",
            label=f"Звено {i + 1} ($L_{i + 1}={link_lengths[i]}$ м)",
            zorder=2,
        )

    # Шарниры (маркеры)
    ax.scatter(
        points_x[0],
        points_y[0],
        color="black",
        s=110,
        marker="s",
        zorder=4,
        label="Основание (0, 0)",
    )
    ax.scatter(
        points_x[1:3],
        points_y[1:3],
        color="white",
        edgecolor="black",
        linewidth=2,
        s=90,
        marker="o",
        zorder=4,
        label="Шарниры",
    )
    ax.scatter(
        points_x[-1],
        points_y[-1],
        color="red",
        s=110,
        marker="D",
        zorder=5,
        label=f"Схват ({points_x[-1]:.3f}, {points_y[-1]:.3f})",
    )

    # Целевая точка и направление схвата
    ax.scatter(
        X_target,
        Y_target,
        color="magenta",
        s=180,
        marker="x",
        linewidth=2,
        zorder=6,
        label=f"Цель ({X_target}, {Y_target})",
    )
    arrow_len = 0.1
    ax.annotate(
        "",
        xy=(points_x[-1] + arrow_len * np.cos(phi_end), points_y[-1] + arrow_len * np.sin(phi_end)),
        xytext=(points_x[-1], points_y[-1]),
        arrowprops=dict(arrowstyle="->", color="red", lw=2),
        zorder=5,
    )

    # Подписи узлов
    node_names = ["O (0, 0)", "$J_2$", "$J_3$", "Схват"]
    for idx, (nx, ny, name) in enumerate(zip(points_x, points_y, node_names)):
        offset = (8, -14) if idx == 0 else (8, 8)
        ax.annotate(
            name,
            (nx, ny),
            textcoords="offset points",
            xytext=offset,
            fontsize=9,
            fontweight="bold",
        )

    ax.set_title(
        "Кинематическая схема 3-звенного плоского манипулятора\n"
        f"($\\theta_1={np.rad2deg(theta_norm[0]):.1f}^\\circ$, "
        f"$\\theta_2={np.rad2deg(theta_norm[1]):.1f}^\\circ$, "
        f"$\\theta_3={np.rad2deg(theta_norm[2]):.1f}^\\circ$, "
        f"$\\phi={np.rad2deg(phi_end):.1f}^\\circ$)",
        fontsize=12,
    )
    ax.set_xlabel("Координата $X$, м", fontsize=10)
    ax.set_ylabel("Координата $Y$, м", fontsize=10)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlim(-0.15, 0.75)
    ax.set_ylim(-0.25, 0.55)
    ax.grid(True, linestyle="--", alpha=0.7)
    ax.legend(loc="upper left", fontsize=9)

    plt.tight_layout()
    if show:
        plt.show()
    return fig


if __name__ == "__main__":
    plot_manipulator(px, py, phi_actual, show=True)
