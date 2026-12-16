library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all; use std.env.all; use work.su_pkg.all;
entity tb_su is end entity;
architecture a of tb_su is signal clk : std_logic := '0'; signal v, qv : std_logic := '0'; signal a : signed(24 downto 0) := (others => '0'); signal q : signed(24 downto 0);
begin clk <= not clk after 5 ns;
 u : entity work.scalar_unit port map (clk, v, '1', '1', '1', a, to_signed(100000, 18), to_unsigned(20, 6), C_S16, (others => '0'), open, open, q, qv, open);
 process begin for i in 0 to 3 loop wait until falling_edge(clk); v <= '1'; a <= to_signed(-300 + 200 * i, 25); end loop; wait until falling_edge(clk); v <= '0'; wait for 200 ns; finish; end process;
 process (clk) begin if rising_edge(clk) and qv = '1' then report integer'image(to_integer(q)); end if; end process;
end architecture;
