"""
路径优化服务
实现TSP（旅行商问题）求解算法，用于优化景点游览顺序
包含Held-Karp动态规划算法（精确求解，适用于<=15个景点）
和分支限界算法（备选方案）
"""

import logging
import math
import time
from typing import Optional

import numpy as np

from app.config import settings
from app.models.attraction import Attraction

logger = logging.getLogger(__name__)


class PathOptimizer:
    """路径优化器
    使用多种算法求解TSP问题，找到最优的景点游览顺序
    """

    def __init__(self):
        """初始化路径优化器"""
        self.tsp_size_limit = settings.TSP_SIZE_LIMIT
        self.timeout = settings.OPTIMIZATION_TIMEOUT
        logger.info(
            f"路径优化器初始化: Held-Karp上限={self.tsp_size_limit}个景点, "
            f"超时={self.timeout}秒"
        )

    def optimize(
        self,
        attractions: list[Attraction],
        distance_matrix: np.ndarray,
        time_matrix: Optional[np.ndarray] = None,
        start_index: int = 0,
        time_limit: Optional[float] = None
    ) -> dict:
        """
        优化景点游览路径
        Args:
            attractions: 景点列表
            distance_matrix: 距离矩阵（米）
            time_matrix: 时间矩阵（秒），可选
            start_index: 起点景点索引（默认为第一个）
            time_limit: 优化时间限制（秒）
        Returns:
            {
                "optimized_order": list[int],  # 优化后的景点索引顺序
                "total_distance": float,        # 总距离（米）
                "total_time": float,            # 总时间（秒）
                "algorithm": str,               # 使用的算法
                "computation_time": float,      # 计算耗时（秒）
            }
        """
        if not attractions:
            return {
                "optimized_order": [],
                "total_distance": 0,
                "total_time": 0,
                "algorithm": "none",
                "computation_time": 0,
            }

        n = len(attractions)
        timeout = time_limit or self.timeout
        start_time = time.time()

        logger.info(f"开始路径优化，景点数量: {n}，起点索引: {start_index}")

        # 根据景点数量选择算法
        if n <= self.tsp_size_limit:
            logger.info(f"使用Held-Karp算法（景点数 {n} <= {self.tsp_size_limit}）")
            result = self._held_karp(distance_matrix, start_index, timeout)
            algorithm = "held_karp"
        elif n <= 25:
            logger.info(f"使用分支限界算法（景点数 {n}）")
            result = self._branch_and_bound(distance_matrix, start_index, timeout)
            algorithm = "branch_and_bound"
        else:
            logger.info(f"使用最近邻启发式算法（景点数 {n} > 25）")
            result = self._nearest_neighbor(distance_matrix, start_index)
            algorithm = "nearest_neighbor"

        computation_time = time.time() - start_time

        # 计算总时间
        total_time = 0
        if time_matrix is not None and time_matrix.shape == distance_matrix.shape:
            order = result["optimized_order"]
            for i in range(len(order) - 1):
                t = time_matrix[order[i]][order[i + 1]]
                total_time += t if not np.isinf(t) else 0

        logger.info(
            f"路径优化完成: 算法={algorithm}, "
            f"总距离={result['total_distance']:.0f}米, "
            f"计算耗时={computation_time:.2f}秒"
        )

        return {
            "optimized_order": result["optimized_order"],
            "total_distance": result["total_distance"],
            "total_time": total_time,
            "algorithm": algorithm,
            "computation_time": computation_time,
        }

    def _held_karp(
        self,
        dist_matrix: np.ndarray,
        start: int,
        timeout: float
    ) -> dict:
        """
        Held-Karp动态规划算法（精确求解TSP）
        时间复杂度: O(n^2 * 2^n)
        空间复杂度: O(n * 2^n)
        适用于 n <= 15 的场景

        Args:
            dist_matrix: 距离矩阵
            start: 起点索引
            timeout: 超时时间（秒）
        Returns:
            最优路径和总距离
        """
        n = dist_matrix.shape[0]
        start_time = time.time()

        # 处理无效距离值
        dist = dist_matrix.copy()
        dist[np.isinf(dist)] = 1e15  # 用极大值替代无穷大

        # dp[S][i] = 从起点出发，经过集合S中的所有节点，最终到达节点i的最短距离
        # S用位掩码表示
        full_mask = (1 << n) - 1

        # 初始化DP表
        # 使用字典存储以节省内存（对于稀疏状态）
        dp = {}
        parent = {}

        # 初始状态：从起点出发，只访问了起点
        dp[(1 << start, start)] = 0.0

        # 逐步扩展状态
        for mask in range(1, full_mask + 1):
            # 检查超时
            if time.time() - start_time > timeout:
                logger.warning("Held-Karp算法超时，切换到启发式算法")
                return self._nearest_neighbor(dist_matrix, start)

            for last in range(n):
                if not (mask & (1 << last)):
                    continue

                prev_mask = mask ^ (1 << last)
                if prev_mask == 0:
                    continue

                state_key = (mask, last)
                if state_key in dp:
                    continue

                best_dist = float('inf')
                best_prev = -1

                for prev in range(n):
                    if not (prev_mask & (1 << prev)):
                        continue

                    prev_state = (prev_mask, prev)
                    if prev_state not in dp:
                        continue

                    new_dist = dp[prev_state] + dist[prev][last]
                    if new_dist < best_dist:
                        best_dist = new_dist
                        best_prev = prev

                if best_prev >= 0:
                    dp[state_key] = best_dist
                    parent[state_key] = best_prev

        # 找到最优终点
        best_total = float('inf')
        best_end = -1

        for end in range(n):
            if end == start:
                continue
            state_key = (full_mask, end)
            if state_key in dp:
                total = dp[state_key] + dist[end][start]
                if total < best_total:
                    best_total = total
                    best_end = end

        # 回溯路径
        if best_end < 0:
            logger.warning("Held-Karp未找到有效路径，使用最近邻算法")
            return self._nearest_neighbor(dist_matrix, start)

        path = []
        mask = full_mask
        current = best_end

        while mask > 0:
            path.append(current)
            state_key = (mask, current)
            if state_key not in parent:
                break
            prev = parent[state_key]
            mask = mask ^ (1 << current)
            current = prev

        path.reverse()

        # 计算实际总距离（使用原始矩阵）
        total_distance = 0
        for i in range(len(path) - 1):
            d = dist_matrix[path[i]][path[i + 1]]
            total_distance += d if not np.isinf(d) else 0
        # 回到起点的距离
        d = dist_matrix[path[-1]][path[0]]
        total_distance += d if not np.isinf(d) else 0

        return {
            "optimized_order": path,
            "total_distance": total_distance,
        }

    def _branch_and_bound(
        self,
        dist_matrix: np.ndarray,
        start: int,
        timeout: float
    ) -> dict:
        """
        分支限界算法求解TSP
        使用最小生成树下界进行剪枝优化

        Args:
            dist_matrix: 距离矩阵
            start: 起点索引
            timeout: 超时时间（秒）
        Returns:
            最优路径和总距离
        """
        n = dist_matrix.shape[0]
        start_time = time.time()

        # 处理无效距离
        dist = dist_matrix.copy()
        dist[np.isinf(dist)] = 1e15

        # 计算初始上界（使用最近邻算法）
        nn_result = self._nearest_neighbor(dist_matrix, start)
        best_distance = nn_result["total_distance"]
        best_path = nn_result["optimized_order"]

        logger.info(f"分支限界初始上界: {best_distance:.0f}米")

        # 分支限界搜索
        # 使用栈实现DFS
        # 状态: (当前路径, 已访问集合, 当前距离)
        initial_state = ([start], {start}, 0.0)
        stack = [initial_state]

        iterations = 0
        while stack:
            iterations += 1

            # 检查超时
            if time.time() - start_time > timeout:
                logger.warning(
                    f"分支限界超时（迭代{iterations}次），返回当前最优解"
                )
                break

            path, visited, current_dist = stack.pop()

            # 剪枝：当前距离已超过上界
            if current_dist >= best_distance:
                continue

            # 所有节点都已访问
            if len(path) == n:
                # 计算回到起点的距离
                return_dist = dist[path[-1]][path[0]]
                total = current_dist + return_dist

                if total < best_distance:
                    best_distance = total
                    best_path = path.copy()
                    logger.debug(f"找到更优解: {total:.0f}米")
                continue

            # 计算下界（使用简化版：当前距离 + 未访问节点的最小出边之和）
            lower_bound = self._calculate_lower_bound(
                dist, path, visited, n, current_dist
            )

            if lower_bound >= best_distance:
                continue  # 剪枝

            # 扩展子节点：按距离排序（优先扩展距离近的节点）
            last = path[-1]
            unvisited = [
                (j, dist[last][j])
                for j in range(n)
                if j not in visited
            ]
            unvisited.sort(key=lambda x: x[1])

            for next_node, edge_dist in unvisited:
                new_dist = current_dist + edge_dist
                if new_dist < best_distance:
                    stack.append((
                        path + [next_node],
                        visited | {next_node},
                        new_dist
                    ))

        logger.info(f"分支限界完成: 迭代{iterations}次, 最优距离={best_distance:.0f}米")

        return {
            "optimized_order": best_path,
            "total_distance": best_distance,
        }

    def _calculate_lower_bound(
        self,
        dist: np.ndarray,
        path: list,
        visited: set,
        n: int,
        current_dist: float
    ) -> float:
        """
        计算路径下界估计
        使用当前距离 + 未访问节点的最小连接成本
        """
        if len(path) == n:
            return current_dist

        lower = current_dist

        # 未访问节点集合
        unvisited = [i for i in range(n) if i not in visited]

        if not unvisited:
            return lower

        # 从当前最后一个节点到最近未访问节点的距离
        last = path[-1]
        min_from_last = min(dist[last][u] for u in unvisited)
        lower += min_from_last

        # 未访问节点之间的最小生成树成本（简化估计）
        # 使用每个未访问节点的最小出边之和 / 2
        if len(unvisited) > 1:
            mst_cost = 0
            for u in unvisited:
                min_edge = min(
                    dist[u][v]
                    for v in range(n)
                    if v != u
                )
                mst_cost += min_edge
            lower += mst_cost / 2  # 除以2避免重复计算

        # 从最后一个未访问节点回到起点的最小距离
        start = path[0]
        min_to_start = min(dist[u][start] for u in unvisited)
        lower += min_to_start

        return lower

    def _nearest_neighbor(
        self,
        dist_matrix: np.ndarray,
        start: int
    ) -> dict:
        """
        最近邻启发式算法
        从起点开始，每次选择最近的未访问节点
        时间复杂度: O(n^2)
        适用于大规模景点集合的快速求解

        Args:
            dist_matrix: 距离矩阵
            start: 起点索引
        Returns:
            路径和总距离
        """
        n = dist_matrix.shape[0]
        dist = dist_matrix.copy()
        dist[np.isinf(dist)] = 1e15

        visited = {start}
        path = [start]
        total_distance = 0.0

        for _ in range(n - 1):
            current = path[-1]
            # 找到最近的未访问节点
            min_dist = float('inf')
            nearest = -1

            for j in range(n):
                if j not in visited and dist[current][j] < min_dist:
                    min_dist = dist[current][j]
                    nearest = j

            if nearest >= 0:
                visited.add(nearest)
                path.append(nearest)
                total_distance += min_dist

        # 计算实际总距离（使用原始矩阵）
        actual_total = 0
        for i in range(len(path) - 1):
            d = dist_matrix[path[i]][path[i + 1]]
            actual_total += d if not np.isinf(d) else 0

        return {
            "optimized_order": path,
            "total_distance": actual_total,
        }

    def optimize_with_2opt(
        self,
        dist_matrix: np.ndarray,
        initial_order: list[int]
    ) -> dict:
        """
        2-opt局部搜索优化
        在初始解的基础上进行2-opt改进

        Args:
            dist_matrix: 距离矩阵
            initial_order: 初始路径顺序
        Returns:
            优化后的路径和总距离
        """
        n = len(initial_order)
        if n < 4:
            return {
                "optimized_order": initial_order,
                "total_distance": self._calc_path_distance(dist_matrix, initial_order),
            }

        dist = dist_matrix.copy()
        dist[np.isinf(dist)] = 1e15

        path = initial_order.copy()
        improved = True

        while improved:
            improved = False
            for i in range(1, n - 2):
                for j in range(i + 1, n):
                    # 计算交换后的距离变化
                    old_dist = dist[path[i - 1]][path[i]] + dist[path[j]][path[(j + 1) % n]]
                    new_dist = dist[path[i - 1]][path[j]] + dist[path[i]][path[(j + 1) % n]]

                    if new_dist < old_dist - 1e-6:  # 避免浮点误差
                        # 执行2-opt交换
                        path[i:j + 1] = path[i:j + 1][::-1]
                        improved = True

        total_distance = self._calc_path_distance(dist_matrix, path)

        return {
            "optimized_order": path,
            "total_distance": total_distance,
        }

    @staticmethod
    def _calc_path_distance(dist_matrix: np.ndarray, path: list[int]) -> float:
        """计算路径总距离"""
        total = 0.0
        for i in range(len(path) - 1):
            d = dist_matrix[path[i]][path[i + 1]]
            total += d if not np.isinf(d) else 0
        return total


# 全局服务实例
path_optimizer = PathOptimizer()
